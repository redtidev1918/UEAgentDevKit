"""Read the current executor's output, record bounded samples and veto later stages."""
import json
import os
import re
import signal
import subprocess
import sys
import time

from . import build_policy, host, jobs
from .host import UNKNOWN


class _Pressure(jobs.Unsafe):
    """An alarm still requires review until the build tree is known to have stopped."""


class Evidence:
    def __init__(self):
        self.position = 0
        self.partial = ""
        self.effective = UNKNOWN
        self.override = False
        self.no_work = False
        self.last_action = None
        self.total = UNKNOWN
        self.executor = UNKNOWN
        self.toolchain = UNKNOWN
        self.adaptive = UNKNOWN
        self.stage = "build"

    def feed(self, line):
        text = line.strip()
        if match := re.fullmatch(r"Executing up to (\d+) actions based on MaxProcessorCount override", text):
            self.effective = int(match[1])
            self.override = True
        elif match := re.fullmatch(r"Executing up to (\d+) processes, one per (?:logical|physical) core", text):
            self.effective = int(match[1])
            self.override = False
        elif match := re.search(r"limiting max parallel actions to (\d+)$", text):
            self.effective = int(match[1])
        elif match := re.match(r"Using (.+?) executor to run (\d+) action", text):
            self.executor = "uba-local" if match[1] == "Unreal Build Accelerator local" else "other"
            self.total = int(match[2])
        elif match := re.match(r"\[(\d+)/(\d+)\]\s+(\w+)", text):
            self.last_action = int(match[1])
            self.total = int(match[2])
        elif text in ("Target is up to date", "Target is up to date.", "All targets are up to date"):
            self.no_work = True
        elif match := re.search(r"Using (Visual Studio [\d.]+|(?:Apple )?clang [\d.]+)", text):
            self.toolchain = match[1]
        elif "[Adaptive Build]" in text:
            self.adaptive = True
        elif match := re.search(r"\*+ (COOK|STAGE|PACKAGE) COMMAND STARTED", text):
            self.stage = match[1].lower()

    def read(self, path, cap, final=False, cancelled=False):
        with path.open("rb") as stream:
            stream.seek(self.position)
            while chunk := stream.read(65536):
                lines = (self.partial + chunk.decode("utf8", "replace")).split("\n")
                self.partial = lines.pop()[-2048:]
                for line in lines:
                    self.feed(line)
                    if cap and self.effective != UNKNOWN and self.effective > cap and (
                            self.override or self.executor != UNKNOWN or self.last_action):
                        raise jobs.Unsafe("Observed parallelism exceeds request")
                if not final:
                    break
            self.position = stream.tell()
        if final and self.partial:
            self.feed(self.partial)
            self.partial = ""
        if cap and self.no_work and not self.last_action and self.executor == UNKNOWN:
            return "no actions"
        if not cap:
            return "automatic"
        if self.override and self.effective == cap and self.executor == "uba-local":
            return "confirmed"
        # Early cancellation can precede the executor header. It never verifies a build.
        if cancelled and self.executor == UNKNOWN and self.last_action is None and self.effective in (UNKNOWN, cap):
            return "pending"
        if final or self.executor != UNKNOWN or self.last_action:
            raise jobs.Unsafe("Cannot confirm the requested local UBT limit. Inspect executor output")
        return "pending"

    def fields(self):
        return dict(stage=self.stage, effective=self.effective, executor=self.executor,
                    last_action=self.last_action, actions=self.total, toolchain=self.toolchain,
                    adaptive_unity=self.adaptive)


class Watch:
    def __init__(self, job, plan, log):
        self.job, self.plan, self.log = job, plan, log
        self.evidence = Evidence()
        self.next = 0
        self.low_since = None
        self.count = 0
        self.failed = False
        self.counters = None
        self.previous = None
        self.floor = plan.get("memory_floor_bytes", 0)
        self.minimum = float("inf")
        self.path = jobs.root() / (job.row["id"] + ".jsonl")

    def record(self, data):
        # Rotate at 512 KiB. Keep two segments, independent of UE log volume.
        if self.path.exists() and self.path.stat().st_size >= 512 * 1024:
            os.replace(self.path, self.path.with_suffix(".previous.jsonl"))
        with self.path.open("a", encoding="utf8") as stream:
            stream.write(json.dumps(data, separators=(",", ":")) + "\n")

    def probe_floor(self):
        # The fast path avoids process enumeration, log reads and SQLite writes.
        available = build_policy.available_bytes()
        if not isinstance(available, int):
            raise jobs.Unsafe("Memory floor probe unavailable")
        self.minimum = min(self.minimum, available)
        if available <= self.floor:
            self.observe(dict(at=time.time(), platform=sys.platform, available=available,
                              probe="memory_floor"), time.monotonic())

    def observe(self, data, now):
        flags = build_policy.indicators(data)
        if not isinstance(data.get("available"), int):
            raise OSError("Memory probe unavailable")
        self.minimum = min(self.minimum, data["available"])
        stop = None
        if self.floor and data["available"] <= self.floor:
            flags.append("available RAM reached floor")
            data["memory_floor_bytes"] = self.floor
            stop = f"Available RAM {data['available']} bytes at or below floor {self.floor}"
        if self.previous and isinstance(self.previous.get("available"), int):
            if data["available"] < 2 * host.GIB and data["available"] < self.previous["available"]:
                flags.append("falling memory headroom")
        if flags:
            if self.low_since is None:
                self.low_since = now
            self.count += 1
        else:
            self.low_since = None
            self.count = 0
        if self.previous:
            for k in ("available", "swap_out", "commit"):
                if isinstance(data.get(k), int) and isinstance(self.previous.get(k), int):
                    data[k + "_delta"] = data[k] - self.previous[k]
        self.previous = data
        if not stop and self.count >= 3 and now - self.low_since >= 10 and (
                len(flags) >= 2 or data["available"] < host.GIB or data.get("pressure") == "critical"):
            if self.plan["pressure_action"] == "stop":
                stop = "Sustained resource pressure"
            else:
                self.job.update(warning="sustained pressure")
        data.pop("processes", None)
        data.update(self.evidence.fields(), requested=self.plan["max_actions"],
                    targets=self.plan["targets"], warnings=flags)
        if stop:
            data["stop"] = stop
            try:
                self.record(data)
                self.job.update(minimum_available=self.minimum, memory_floor_bytes=self.floor,
                                stop_available=data["available"], warning=stop)
            except (OSError, ValueError) as exc:
                raise jobs.Unsafe("Could not record pressure alarm") from exc
            raise _Pressure(stop)
        self.record(data)

    def tick(self, final=False, code=None):
        try:
            check = self.evidence.read(self.log, self.plan["max_actions"], final and code == 0)
        except OSError as exc:
            raise jobs.Unsafe("Cannot read managed build log") from exc
        now = time.monotonic()
        if not final and now < self.next:
            return
        self.next = now + (15 if self.plan["monitor"] == "minimal" else 5)
        values = dict(self.evidence.fields(), verification=check)
        if final:
            values["exit"] = code
        if self.plan["monitor"] != "off" and not self.failed:
            try:
                data = host.sample()
                if self.counters:
                    values_from_os = host.attempt(self.counters.read)
                    if isinstance(values_from_os, dict):
                        data.update(values_from_os)
                if isinstance(data.get("compiler_rss"), int):
                    values["peak_compiler_rss"] = max(self.job.row.get("peak_compiler_rss", 0), data["compiler_rss"])
                self.observe(data, now)
                values["minimum_available"] = self.minimum
            except jobs.Unsafe:
                raise
            except Exception as exc:
                self.failed = True
                values["monitor_error"] = type(exc).__name__
                if self.plan["policy"] == "conservative" or self.floor:
                    raise jobs.Unsafe("Monitoring failed during guarded build") from exc
                print("Resource sampling unavailable. Inspect resource status.", file=sys.stderr)
        self.job.update(**values)


def stop_owned(process):
    """Only the process group/tree started by this invocation."""
    if process.poll() is not None:
        return False
    if sys.platform == "darwin":
        try:
            os.killpg(process.pid, signal.SIGTERM)
            return process.wait(5) != 0
        except ProcessLookupError:
            return False
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
    else:
        result = subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                                capture_output=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return process.wait(10) != 0 and result.returncode == 0
    return process.wait(10) != 0


def _stop_for_pressure(job, process):
    """Accept only a live, identified direct build whose entire observed tree exits."""
    if process.poll() is not None:
        raise jobs.Unsafe("Could not confirm live build identity at pressure alarm")
    if job.row["child"][1] in (None, UNKNOWN):
        # The live Popen handle still belongs to this invocation. Missing birth
        # evidence precludes retry even when OS cancellation succeeds.
        stop_owned(process)
        raise jobs.Unsafe("Build child identity unavailable")
    try:
        root = host.psutil.Process(process.pid)
        if (root.pid, root.create_time()) != tuple(job.row["child"]):
            raise jobs.Unsafe("Build child changed before cancellation")
        tree = [root, *root.children(recursive=True)]
        identities = [(p.pid, p.create_time()) for p in tree]
        if not root.is_running():
            raise jobs.Unsafe("Build child exited before cancellation")
    except jobs.Unsafe:
        raise
    except Exception as exc:
        stop_owned(process)
        raise jobs.Unsafe("Could not inspect the managed build tree") from exc
    if not stop_owned(process):
        raise jobs.Unsafe("Could not confirm managed build cancellation")
    _, survivors = host.psutil.wait_procs(tree, timeout=2)
    if survivors or any(p.is_running() for p in tree):
        raise jobs.Unsafe("Managed build descendants remain after cancellation")
    if sys.platform == "darwin":
        try:
            os.killpg(process.pid, 0)
        except ProcessLookupError:
            pass
        else:
            raise jobs.Unsafe("Managed process group remains after cancellation")
    job.update(child_exit=process.returncode, stopped_processes=identities)


def supervise(job, plan, path, process, budget, timeout):
    watch = Watch(job, plan, path)
    cleanup = True
    try:
        job.running(process, stage="build")
        if plan["monitor"] == "standard" and sys.platform == "win32":
            query = host.attempt(host.WindowsCounters)
            if query != UNKNOWN:
                watch.counters = query
        deadline = time.monotonic() + timeout
        next_check = time.monotonic() + 1
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(process.args, timeout)
            try:
                code = process.wait(min(.2 if watch.floor else 1, remaining))
            except subprocess.TimeoutExpired:
                if watch.floor:
                    watch.probe_floor()
                    if time.monotonic() < next_check:
                        continue
                    next_check = time.monotonic() + 1
                budget.check()
                watch.tick()
                continue
            job.update(exit=code)
            watch.tick(True, code)
            return code
    except _Pressure as alarm:
        job.update(**watch.evidence.fields(), verification="unverified")
        if job.row["kind"] not in ("build", "automation") or watch.failed:
            raise jobs.Unsafe(str(alarm)) from alarm
        cleanup = False
        try:
            _stop_for_pressure(job, process)
            # A fast alarm may have arrived before the regular log poll.
            watch.evidence.read(path, plan["max_actions"], final=True, cancelled=True)
            job.update(**watch.evidence.fields())
        except jobs.Unsafe:
            raise
        except Exception as exc:
            raise jobs.Unsafe("Could not verify managed cancellation") from exc
        raise jobs.ControlledStop(str(alarm)) from alarm
    except jobs.Unsafe:
        job.update(**watch.evidence.fields(), verification="unverified")
        raise
    finally:
        if watch.counters:
            host.attempt(watch.counters.close)
        try:
            if cleanup:
                stop_owned(process)
        except (OSError, subprocess.SubprocessError) as error:
            raise jobs.Unsafe("Could not confirm managed child cancellation") from error
