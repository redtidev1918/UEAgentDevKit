"""Per-user admission and recovery across independent DevKit processes."""
from contextlib import contextmanager, closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import time
import uuid

from . import host


def root():
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / "Library/Logs")) / "UEAgentDevKit/Resources"


def identity(pid):
    if host.psutil is None:
        return host.UNKNOWN
    try:
        return host.psutil.Process(pid).create_time()
    except host.psutil.NoSuchProcess:
        return None
    except host.psutil.Error:
        return host.UNKNOWN


def boot():
    return host.attempt(lambda: host.psutil.boot_time())


@contextmanager
def database(write=False):
    path = root() / "jobs.sqlite3"
    if not write and not path.exists():
        yield None
        return
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with closing(sqlite3.connect(path.as_uri() + ("?mode=rwc" if write else "?mode=ro"),
                                     timeout=2, uri=True)) as db, db:
            if write:
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, active INTEGER, data TEXT)")
            yield db
    except sqlite3.Error as exc:
        raise ValueError(f"Cannot verify resource ledger, preserve it and inspect before retry: {exc}") from exc


def save(db, row):
    row["updated"] = time.time()
    db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?)",
               (row["id"], int(row["state"] in ("planned", "running") or row.get("hold", False)), json.dumps(row)))


def alive(row, name):
    if not row.get(name):
        return False
    pid, start = row[name]
    actual = identity(pid)
    if actual is None:
        return False
    if host.UNKNOWN in (actual, start) or start is None:
        return host.UNKNOWN
    return abs(actual - start) < .01


def classify(row):
    if row["state"] not in ("planned", "running"):
        return row
    current = boot()
    reboot = host.UNKNOWN not in (current, row["boot"]) and abs(current - row["boot"]) > 5
    owner = alive(row, "owner")
    if not reboot and owner is True:
        return row
    child = False if reboot else alive(row, "child")
    if child is True:
        return dict(row, state="running", reason="orphaned child still running")
    uncertain = not reboot and host.UNKNOWN in (owner, child)
    return dict(row, state="unknown" if uncertain else "interrupted", hold=True,
                reason="boot changed" if reboot else "unverified PID" if uncertain else "owner gone or PID reused")


def rows(db, active=True):
    if db is None:
        return []
    suffix = " WHERE active=1" if active else " ORDER BY rowid DESC LIMIT 100"
    return [classify(json.loads(value)) for value, in db.execute("SELECT data FROM jobs" + suffix)]


def status():
    with database() as db:
        recent = rows(db, False)
        active = rows(db)
    failures = 0
    pending = pressure = False
    for row in recent:
        if row["kind"] in ("build", "automation", "uap", "package", "plugin", "reported-freeze"):
            if row["state"] == "completed" and row.get("verification") in ("confirmed", "no actions"):
                break
            pending |= row["state"] in ("interrupted", "unknown")
            pressure |= row["state"] == "pressure_stopped"
    for row in recent:
        if row["state"] not in ("failed", "interrupted", "unknown"):
            break
        failures += 1
    held = any(r.get("hold") for r in active)
    recovery = ("Inspect processes, last stage and system events. Propose one change. "
                "Only acknowledge the exact incident after explicit approval." if held else
                "No approval required. Recheck resources and plan a single target." if pending or pressure else
                "No incident requires acknowledgement.")
    return dict(active=active, latest=recent[:1], consecutive_failures=failures, approval_required=held,
                recovery_pending=pending, conservative_next=pending or pressure,
                counts={s: sum(r["state"] == s for r in recent)
                for s in {r["state"] for r in recent}}, window=len(recent),
                recovery=recovery)


def report_freeze():
    row = dict(id=uuid.uuid4().hex, state="interrupted", hold=True, kind="reported-freeze", started=time.time())
    with database(True) as db:
        save(db, row)
    return row


def acknowledge(key, approved):
    if not approved:
        raise ValueError("Explicit approval required")
    with database(True) as db:
        for row in rows(db):
            if row["id"] != key:
                continue
            if not row.get("hold") or row["state"] in ("running", "planned"):
                raise ValueError("Cannot clear a live task")
            if row.get("reason") != "boot changed" and any(alive(row, name) is True for name in ("owner", "child")):
                raise ValueError("A recorded process is still running")
            row.update(hold=False, acknowledged=time.time())
            save(db, row)
            return row
    raise ValueError("No pending incident with this ID")


class Unsafe(ValueError):
    """Interrupted or unverified execution requiring explicit review."""


class ControlledStop(Unsafe):
    """The monitor stopped its own build and verified termination."""

    job_id = None
    cold_binding = False


class Job:
    def __init__(self, kind, project=None, plan=None):
        plan = plan or {}
        self.overlap = plan.get("overlap", False)
        self.row = dict(id=uuid.uuid4().hex, kind=kind, started=time.time(),
                        owner=(os.getpid(), identity(os.getpid())), boot=boot(), state="planned",
                        project=hashlib.sha256(os.path.normcase(str(project)).encode()).hexdigest()[:16],
                        overlap=self.overlap, targets=plan.get("targets", {}), policy=plan.get("policy"),
                        requested=plan.get("max_actions"), reasons=plan.get("risks", []))
        if plan.get("retry_of"):
            self.row["retry_of"] = plan["retry_of"]

    def __enter__(self):
        with database(True) as db:
            for other in rows(db):
                if other.get("hold") or not (self.overlap and other.get("overlap")):
                    raise ValueError(f"Resource gate: {other['state']} {other['id']}. See ueagent resources status")
            save(db, self.row)
        return self

    def update(self, **values):
        self.row.update(values)
        with database(True) as db:
            save(db, self.row)

    def running(self, process=None, **values):
        self.update(state="running", child=(process.pid, identity(process.pid)) if process else None, **values)

    def __exit__(self, exc, error, tb):
        if isinstance(error, ControlledStop):
            error.job_id = self.row["id"]
            error.cold_binding = self.row.get("cold_binding", False)
            self.update(state="pressure_stopped", hold=False, reason=str(error)[:180],
                        verification="unverified")
        elif isinstance(error, Unsafe):
            self.update(state="interrupted", hold=True, reason=str(error)[:180])
        elif isinstance(error, (KeyboardInterrupt, subprocess.TimeoutExpired)):
            self.update(state="cancelled", reason=type(error).__name__)
        elif error:
            self.update(state="failed", reason=type(error).__name__)
        elif self.row.get("exit", 0):
            self.update(state="failed")
        else:
            self.update(state="completed")
