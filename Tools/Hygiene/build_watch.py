"""Wait for the owned build, optionally observe it and verify requested limits after exit."""
import json
import os
import re
import signal
import subprocess
import sys
import time

from . import host, jobs
from .host import UNKNOWN


class Evidence:
    def __init__(self):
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

    def read(self, path, cap):
        # Read the finished UBT log once. Diagnostics never steer a live build.
        with path.open(encoding="utf8", errors="replace") as stream:
            for line in stream:
                self.feed(line)
                if cap and self.override and self.effective > cap:
                    raise jobs.Unsafe("Observed parallelism exceeds request")
        if not cap:
            return "automatic"
        if self.no_work and not self.last_action and self.executor == UNKNOWN:
            return "no actions"
        if self.override and self.effective == cap and self.executor == "uba-local":
            return "confirmed"
        raise jobs.Unsafe("Cannot confirm the requested local UBT limit. Inspect executor output")

    def fields(self):
        return dict(stage=self.stage, effective=self.effective, executor=self.executor,
                    last_action=self.last_action, actions=self.total, toolchain=self.toolchain,
                    adaptive_unity=self.adaptive)


def record(path, data):
    # Rotate at 512 KiB and keep just two segments.
    if path.exists() and path.stat().st_size >= 512 * 1024:
        os.replace(path, path.with_suffix(".previous.jsonl"))
    with path.open("a", encoding="utf8") as stream:
        stream.write(json.dumps(data, separators=(",", ":")) + "\n")


def sample(path, summary, warning_bytes, counters):
    """Record telemetry without access to a child process or the job database."""
    data = host.sample()
    data.pop("processes", None)
    if counters:
        data.update(counters.read())
    free = data["available"]
    if isinstance(free, int):
        summary["minimum_available"] = min(free, summary.get("minimum_available", free))
        if warning_bytes and free <= warning_bytes and "warning" not in summary:
            summary["warning"] = "low available RAM"
            host.attempt(lambda: print("Resource warning: low available RAM. Build continues.", file=sys.stderr))
    if isinstance(data.get("compiler_rss"), int):
        summary["peak_compiler_rss"] = max(data["compiler_rss"], summary.get("peak_compiler_rss", 0))
    record(path, data)


def stop_owned(process):
    """Only the process group/tree started by this invocation."""
    if process.poll() is not None:
        return
    if sys.platform == "darwin":
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(5)
            return
        except ProcessLookupError:
            return
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
    else:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                       capture_output=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    process.wait(10)


def supervise(job, plan, path, process, budget, timeout):
    summary = {}
    counters = None
    deadline = time.monotonic() + timeout
    interval = 15 if plan["monitor"] == "minimal" else 5
    next_sample = 0
    try:
        job.running(process, stage="build")
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(process.args, timeout)
            try:
                code = process.wait(min(1, remaining))
            except subprocess.TimeoutExpired:
                budget.check()
                code = None
            if (plan["monitor"] != "off" and "monitor_error" not in summary
                    and (code is not None or time.monotonic() >= next_sample)):
                try:
                    if not next_sample and plan["monitor"] == "standard" and sys.platform == "win32":
                        query = host.attempt(host.WindowsCounters)
                        counters = None if query == UNKNOWN else query
                    sample(jobs.root() / (job.row["id"] + ".jsonl"), summary,
                           plan.get("memory_warning_bytes", 0), counters)
                    next_sample = time.monotonic() + interval
                except Exception as exc:
                    summary["monitor_error"] = type(exc).__name__
            if code is not None:
                break
    except BaseException:
        try:
            stop_owned(process)
        except (OSError, subprocess.SubprocessError) as error:
            raise jobs.Unconfirmed("Could not confirm managed child cancellation") from error
        raise
    finally:
        if counters:
            host.attempt(lambda: counters.close())

    # An unavailable log cannot override the compiler's exit status.
    cap = plan["max_actions"] if code == 0 else None
    evidence = Evidence()
    check = host.attempt(lambda: evidence.read(path, cap))
    job.update(exit=code, verification="unverified" if check == UNKNOWN or code else check,
               **summary, **evidence.fields())
    if cap and check == UNKNOWN:
        raise jobs.Unsafe("Cannot verify requested UBT concurrency. Inspect executor output")
    return code
