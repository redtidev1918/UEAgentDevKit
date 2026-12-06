"""Read local macOS editor identity and TCP listener ownership."""
from pathlib import Path
import re
import subprocess


def snapshot():
    import psutil

    processes = []
    for process in psutil.process_iter(("name",)):
        if not re.fullmatch(r"(?:UnrealEditor|UE4Editor)(?:-[\w-]+)?", process.info["name"] or ""):
            continue
        identity = {"ProcessId": process.pid, "ExecutablePath": None, "CommandLine": None,
                    "ProjectArguments": []}
        try:
            args = process.cmdline()
            identity.update(ExecutablePath=process.exe(), CommandLine=" ".join(args), Arguments=args[1:],
                            ProjectArguments=[arg for arg in args[1:]
                                              if Path(arg).suffix.lower() == ".uproject"
                                              and Path(arg).is_absolute()])
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            pass
        processes.append(identity)

    result = subprocess.run(
        ["/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn"],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode and (result.returncode != 1 or result.stderr.strip() or result.stdout.strip()):
        raise RuntimeError(result.stderr.strip() or "Could not enumerate TCP listeners")
    listeners = []
    pid = None
    for line in result.stdout.splitlines():
        if line.startswith("p"):
            pid = int(line[1:])
        elif line.startswith("n") and pid is not None:
            address, _, port = line[1:].rpartition(":")
            if port.isdecimal():
                listeners.append({"LocalAddress": address.strip("[]").replace("*", "0.0.0.0"),
                                  "LocalPort": int(port), "OwningProcess": pid})
    return {"processes": processes, "listeners": listeners}
