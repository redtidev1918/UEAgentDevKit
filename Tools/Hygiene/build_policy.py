"""Plan single-target compilation and gate workflows that cannot forward UBT limits."""
import re

from . import host, jobs, storage
from .host import GIB, UNKNOWN

POLICIES = ("auto", "conservative", "balanced", "performance")
MONITORS = ("standard", "minimal", "off")


def options(parser):
    parser.add_argument("--build-policy", choices=POLICIES)
    parser.add_argument("--max-actions", type=int, help="Per-invocation upper bound, subject to resource policy")
    parser.add_argument("--monitor", choices=MONITORS, help="Resource sampling level")
    parser.add_argument("--dry-run", action="store_true", help="Print a read-only JSON plan without invoking UE")


def settings(project, args):
    cfg = storage.policy(project)
    for key, name in (("buildPolicy", "build_policy"), ("resourceMonitor", "monitor"),
                      ("maxParallelActions", "max_actions")):
        value = getattr(args, name, None)
        if value is not None:
            if name == "max_actions" and value < 1:
                raise ValueError("--max-actions must be positive")
            cfg[key] = value
    if (cfg["buildPolicy"] not in POLICIES or cfg["resourceMonitor"] not in MONITORS
            or cfg["pressureAction"] not in ("stop", "warn") or not 0 <= cfg["maxParallelActions"] <= 1024):
        raise ValueError("Invalid build policy, monitor, pressure action or action limit")
    return cfg


def indicators(data):
    flags = []
    free = data.get("available", UNKNOWN)
    if free != UNKNOWN and free < GIB:
        flags.append("low available RAM")
    limit, used = data.get("commit_limit", UNKNOWN), data.get("commit", UNKNOWN)
    if UNKNOWN not in (limit, used) and limit and used >= .95 * limit:
        flags.append("high commit")
    if data.get("pressure") in ("warning", "critical"):
        flags.append("memory pressure")
    return flags


def decide(cfg, data, targets, kind, fresh=False, rebuild=False, history=None, peak=0):
    history = history or {}
    risks, blocked = [], []
    artifacts = data.get("artifacts", {})
    cold = fresh or rebuild or any(not isinstance(artifacts.get(t), dict)
                                  or artifacts[t]["pch"] != "candidate" for t in targets)
    if cold:
        risks.append("cold or PCH reuse unconfirmed")
    if len(targets) > 1:
        risks.append("multiple targets")
    free = data.get("available", UNKNOWN)
    ram = data.get("physical", UNKNOWN)
    limited = UNKNOWN in (free, ram) or free < 4 * GIB or ram < 24 * GIB
    if limited:
        risks.append("limited memory headroom")
    if UNKNOWN in (free, ram) or data.get("processes", UNKNOWN) == UNKNOWN:
        blocked.append("unknown host memory or process inventory")
    if (free != UNKNOWN and free < GIB) or data.get("pressure") == "critical":
        blocked.append("critical memory pressure")
    flags = indicators(data)
    risks.extend(flags)
    external = False
    uncertain = False
    for role in ("project", "engine", "output", "temp"):
        volume = data.get("volumes", {}).get(role)
        if not isinstance(volume, dict) or volume.get("free", UNKNOWN) == UNKNOWN:
            blocked.append(f"unknown {role} space")
            continue
        if volume["free"] < cfg["reserveGiB"] * GIB + peak:
            blocked.append(f"{role} disk reserve")
        external |= volume["external"] is True
        uncertain |= volume["external"] == UNKNOWN
    if external:
        risks.append("external storage")
    if uncertain:
        risks.append("storage attachment unknown")
    missing_pressure = (data.get("platform") == "win32" and data.get("commit_limit") == UNKNOWN
                        or data.get("platform") == "darwin" and data.get("pressure") == UNKNOWN)
    if missing_pressure:
        risks.append("OS pressure evidence unavailable")
    processes = data.get("processes")
    competing = isinstance(processes, list) and any(
        r["name"] in host.COMPILERS | {"unrealbuildtool", "automationtool", "shadercompileworker"}
        for r in processes)
    if competing:
        risks.append("other compiler activity")
    active = history.get("active", [])
    recent = history.get("latest", [])
    recovering = bool(recent and recent[0]["state"] in ("interrupted", "unknown") or history.get("recovery_pending"))
    if recovering:
        risks.append("previous interruption")
    mode = cfg["buildPolicy"]
    high = bool(recovering or flags or (limited and competing)
                or (cold and (limited or competing or (len(targets) > 1 and
                                                       (external or uncertain or missing_pressure)))))
    if high or mode == "conservative":
        selected = "conservative"
    else:
        selected = "balanced" if mode == "auto" else mode
    overlap = selected == "performance" and cfg["allowHeavyOverlap"]
    for row in active:
        if row.get("hold") or not (overlap and row.get("overlap")):
            blocked.append(f"{row['state']} {row['id']}: inspect resources status")
    cap = cfg["maxParallelActions"] or None
    serial = cfg["serialTargets"] or selected == "conservative"
    if selected == "conservative":
        cap = 1
        if competing:
            blocked.append("wait for unrelated compiler work to finish")
    elif cap and free != UNKNOWN and selected != "performance":
        cap = min(cap, max(1, int(free // (2 * GIB))))
    if kind in ("package", "plugin") and (serial or cap):
        blocked.append("UAT cannot guarantee a global limit or separate targets here; build one target and reassess")
    if len(targets) > 1 and not serial and cold:
        risks.append("check individual target dependencies before joint build")
    if kind == "build" and len(targets) != 1:
        blocked.append("select a single target, then reassess")
    if data.get("version", UNKNOWN) == UNKNOWN:
        blocked.append("engine version unknown")
    if cap and not str(data.get("version")).startswith(("5.8.", "5.9.")):
        blocked.append("UBT action limit path unverified for this version")
    monitor = cfg["resourceMonitor"]
    if high and monitor == "off":
        blocked.append("sampling required for high-risk build")
    return dict(kind=kind, targets=targets, policy=selected, requested_policy=mode,
                max_actions=cap, effective_actions=UNKNOWN, serial_targets=serial, overlap=overlap,
                monitor=monitor, pressure_action="stop" if high else cfg["pressureAction"],
                risks=risks, blocked=blocked, allowed=not blocked, host=data,
                workload="rebuild" if rebuild else "cold" if cold else "incremental candidate",
                fresh=fresh, reuse="UBT decides. Preserve matching PCHs and intermediates.",
                phases=["build", "cook", "stage", "package"] if kind == "package" else
                       ["build", "automation"] if kind == "automation" else ["build"],
                estimated_peak_bytes=peak, managed=active)


def plan(project, engine, args, kind, targets, output=None):
    from .recovery import ART
    cfg = settings(project, args)
    if not targets or any(not re.fullmatch(r"[A-Za-z0-9_]+", t) for t in targets):
        raise ValueError("Expected named UBT targets")
    if project.suffix.lower() != ".uproject" or not project.is_file():
        raise ValueError("Select a project file")
    snapshot = host.probe(project, engine, output or ART, targets)
    peak = getattr(args, "peak_gib", None)
    if peak is None:
        peak = cfg["packagePeakGiB"] if kind == "package" else 2
    if peak <= 0:
        raise ValueError("Expected positive peak GiB")
    return decide(cfg, snapshot, targets, kind, getattr(args, "fresh", False),
                  getattr(args, "rebuild", False), jobs.status(), peak * GIB)


def require(plan):
    if not plan["allowed"]:
        raise ValueError("Build blocked: " + " | ".join(plan["blocked"]))


def package_plan(args):
    project = args.project.resolve(strict=True)
    return plan(project, args.engine, args, "package",
                {project.stem: "Shipping", project.stem + "Editor": "Development"})
