"""Read the current executor's output, record bounded samples and veto later stages."""
import json
import os
import re
import signal
import subprocess
import sys
import time

from . import host, jobs
from .build_policy import indicators
from .host import UNKNOWN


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

    def read(self, path, cap, final=False):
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
        self.path = jobs.root() / (job.row["id"] + ".jsonl")

    def record(self, data):
        # Rotate at 512 KiB. Keep two segments, independent of UE log volume.
        if self.path.exists() and self.path.stat().st_size >= 512 * 1024:
            os.replace(self.path, self.path.with_suffix(".previous.jsonl"))
        with self.path.open("a", encoding="utf8") as stream:
            stream.write(json.dumps(data, separators=(",", ":")) + "\n")

    def observe(self, data, now):
        flags = indicators(data)
        if not isinstance(data.get("available"), int):
            raise OSError("Memory probe unavailable")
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
        if self.count >= 3 and now - self.low_since >= 10 and (
                len(flags) >= 2 or data["available"] < host.GIB or data.get("pressure") == "critical"):
            if self.plan["pressure_action"] == "stop":
                raise jobs.Unsafe("Sustained resource pressure. Inspect samples before resuming")
            self.job.update(warning="sustained pressure")
        data.pop("processes", None)
        data.update(self.evidence.fields(), requested=self.plan["max_actions"],
                    targets=self.plan["targets"], warnings=flags)
        self.record(data)

    def tick(self, final=False, code=None):
        check = self.evidence.read(self.log, self.plan["max_actions"], final and code == 0)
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
                values["minimum_available"] = min(data["available"], self.job.row.get("minimum_available", float("inf")))
                if isinstance(data.get("compiler_rss"), int):
                    values["peak_compiler_rss"] = max(self.job.row.get("peak_compiler_rss", 0), data["compiler_rss"])
                self.observe(data, now)
            except jobs.Unsafe:
                raise
            except Exception as exc:
                self.failed = True
                values["monitor_error"] = type(exc).__name__
                if self.plan["policy"] == "conservative":
                    raise jobs.Unsafe("Monitoring failed during conservative build") from exc
                print("Resource sampling unavailable. Inspect resource status.", file=sys.stderr)
        self.job.update(**values)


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
    watch = Watch(job, plan, path)
    try:
        job.running(process, stage="build")
        if plan["monitor"] == "standard" and sys.platform == "win32":
            query = host.attempt(host.WindowsCounters)
            if query != UNKNOWN:
                watch.counters = query
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(process.args, timeout)
            try:
                code = process.wait(min(1, remaining))
            except subprocess.TimeoutExpired:
                budget.check()
                watch.tick()
                continue
            job.update(exit=code)
            watch.tick(True, code)
            return code
    except jobs.Unsafe:
        job.update(**watch.evidence.fields(), verification="unverified")
        raise
    finally:
        if watch.counters:
            host.attempt(watch.counters.close)
        try:
            stop_owned(process)
        except (OSError, subprocess.SubprocessError) as error:
            raise jobs.Unsafe("Could not confirm managed child cancellation") from error
