"""Plan single-target compilation and gate workflows that cannot forward UBT limits."""
import argparse
import re

from . import host, jobs, storage
from .host import GIB, UNKNOWN

POLICIES = ("auto", "conservative", "balanced", "performance")
MONITORS = ("standard", "minimal", "off")


def options(parser, *, direct=False, package=False):
    parser.add_argument("--build-policy", choices=POLICIES)
    parser.add_argument("--max-actions", type=int, help="Explicit UBT action limit (default: UBT decides)")
    parser.add_argument("--monitor", choices=MONITORS, help="Resource sampling level")
    if direct or package:
        parser.add_argument("--no-uba", action="store_true",
                            help="Disable UBA for this Windows UE 5.9 build only")
    if direct:
        group = parser.add_argument_group("Single-target UBT controls",
                                          "These options apply only to compilation in resources plan/build or run --native.")
        group.add_argument("--no-uba-detour", action="store_true",
                           help="Pass -UBANoDetour to this Windows UE 5.9 build only")
        group.add_argument("--memory-warning-mib", type=int, default=0, metavar="MIB",
                           help="Warn at or below this much available RAM without stopping compilation (0 disables this warning)")
        # Accept scripts written against the pre-release CLI. No cancellation or retry.
        group.add_argument("--memory-floor-mib", type=int, dest="memory_warning_mib", help=argparse.SUPPRESS)
        group.add_argument("--retry-on-pressure", action="store_true", help=argparse.SUPPRESS)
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
            or cfg["pressureAction"] != "warn" or not 0 <= cfg["maxParallelActions"] <= 1024):
        raise ValueError("Invalid build policy, monitor, pressure action or action limit")
    return cfg


def supports_no_detour(platform, version):
    return platform == "win32" and bool(re.fullmatch(r"5\.9\.\d+", str(version)))


def uba_args(plan, platform, version, *, via_uat=False):
    disabled = bool(plan.get("no_uba"))
    no_detour = bool(plan.get("no_uba_detour"))
    if not (disabled or no_detour):
        return []
    if disabled and no_detour:
        raise ValueError("--no-uba and --no-uba-detour cannot be combined")
    if not supports_no_detour(platform, version):
        raise ValueError("UBA controls require Windows UE 5.9")
    if disabled:
        return ["-UBTArgs=-NoUBA" if via_uat else "-NoUBA"]
    if via_uat:
        raise ValueError("--no-uba-detour requires a direct single-target build")
    return ["-UBANoDetour"]


def compiler_active(processes):
    names = host.COMPILERS | {"unrealbuildtool", "automationtool", "shadercompileworker"}
    return any(row["name"] in names for row in processes)


def decide(cfg, data, targets, kind, fresh=False, rebuild=False, history=None, peak=0, *, project=None,
           no_uba=False, no_uba_detour=False, memory_warning_bytes=0):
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
    # Only explicit settings change UBT scheduling.
    if not isinstance(free, int) or not isinstance(ram, int):
        risks.append("host memory unavailable")
    if data.get("pressure") in ("warning", "critical"):
        risks.append("memory pressure")
    if memory_warning_bytes and isinstance(free, int) and free <= memory_warning_bytes:
        risks.append(f"available RAM at or below --memory-warning-mib {memory_warning_bytes // 1024**2}")
    if no_uba and not supports_no_detour(data.get("platform"), data.get("version")):
        blocked.append("--no-uba requires Windows UE 5.9")
    if no_uba and kind not in ("build", "automation", "package"):
        blocked.append("--no-uba requires direct compilation or package-build")
    if no_uba and no_uba_detour:
        blocked.append("--no-uba and --no-uba-detour cannot be combined")
    if no_uba_detour and not supports_no_detour(data.get("platform"), data.get("version")):
        blocked.append("--no-uba-detour requires Windows UE 5.9")
    if (no_uba_detour or memory_warning_bytes) and (
            kind not in ("build", "automation") or len(targets) != 1):
        blocked.append("these controls require a direct single-target build")
    external = False
    uncertain = False
    for role in ("project", "engine", "output", "temp"):
        volume = data.get("volumes", {}).get(role)
        if not isinstance(volume, dict) or not isinstance(volume.get("free"), int):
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
    if not isinstance(processes, list):
        risks.append("unknown process inventory")
    elif compiler_active(processes):
        risks.append("other compiler activity")
    active = history.get("active", [])
    mode = cfg["buildPolicy"]
    selected = "balanced" if mode == "auto" else mode
    overlap = selected == "performance" and cfg["allowHeavyOverlap"]
    for row in active:
        if jobs.conflicts(row, project, overlap):
            blocked.append(f"{row['state']} {row['id']}: inspect resources status")
    cap = cfg["maxParallelActions"] or None
    serial = cfg["serialTargets"] or selected == "conservative"
    if selected == "conservative":
        cap = 1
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
    return dict(kind=kind, targets=targets, policy=selected, requested_policy=mode,
                no_uba=no_uba, no_uba_detour=no_uba_detour, memory_warning_bytes=memory_warning_bytes,
                max_actions=cap, effective_actions=UNKNOWN, serial_targets=serial, overlap=overlap,
                monitor=monitor, pressure_action="warn",
                risks=risks, blocked=blocked, allowed=not blocked, host=data,
                workload="rebuild" if rebuild else "cold" if cold else "incremental candidate",
                fresh=fresh, reuse="UBT decides. Preserve matching PCHs and intermediates.",
                phases=["build", "cook", "stage", "package"] if kind == "package" else
                       ["build", "automation"] if kind == "automation" else ["build"],
                estimated_peak_bytes=peak, managed=active)


def plan(project, engine, args, kind, targets, output=None):
    from .recovery import ART
    cfg = settings(project, args)
    warning = getattr(args, "memory_warning_mib", 0)
    if warning < 0:
        raise ValueError("--memory-warning-mib must be nonnegative")
    no_detour = getattr(args, "no_uba_detour", False)
    no_uba = getattr(args, "no_uba", False)
    if (warning or no_detour or no_uba) and kind == "automation" and not getattr(args, "native", False):
        raise ValueError("These build controls require run --native")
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
                  getattr(args, "rebuild", False), jobs.status(), peak * GIB,
                  project=project, no_uba=no_uba, no_uba_detour=no_detour, memory_warning_bytes=warning * 1024**2)


def require(plan):
    if not plan["allowed"]:
        raise ValueError("Build blocked: " + " | ".join(plan["blocked"]))


def package_plan(args):
    project = args.project.resolve(strict=True)
    return plan(project, args.engine, args, "package",
                {project.stem: "Shipping", project.stem + "Editor": "Development"})
