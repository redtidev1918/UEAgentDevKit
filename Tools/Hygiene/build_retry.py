"""One opt-in replan after a verified pressure stop. Never resolve a hold here."""
import copy
import sys
import time

from . import build_policy, host, jobs


def wait_for_headroom(original, *, timeout=120, stable=10):
    deadline = time.monotonic() + timeout
    since = None
    while time.monotonic() < deadline:
        if jobs.status()["active"]:
            raise ValueError("Another job or incident is active. Retry withheld.")
        data = host.sample()
        free = data.get("available")
        if not isinstance(free, int) or not isinstance(data.get("processes"), list):
            raise ValueError("Cannot verify headroom for retry")
        busy = build_policy.compiler_active(data["processes"])
        now = time.monotonic()
        if busy or free < original or build_policy.indicators(data):
            since = None
        elif since is None:
            since = now
        elif now - since >= stable and now < deadline:
            return
        time.sleep(1)
    raise ValueError("Resource headroom did not stabilize. Build stopped without retry.")


def run(args, plan, attempt):
    try:
        return attempt(plan)
    except jobs.ControlledStop as stop:
        if not stop.job_id:
            raise
        print(f"Build {stop.job_id}: {stop}. Managed processes stopped. "
              "Check resources status before the next build. This stop needs no acknowledgement.",
              file=sys.stderr, flush=True)
        if not plan.get("retry_on_pressure"):
            raise
        if stop.cold_binding:
            raise ValueError("Cold native build stopped. Preserve the run and use a new clean "
                             "workspace for strict provenance. No retry.") from stop
        previous = stop.job_id

    print(f"Managed build {previous} stopped under pressure. Waiting for headroom before one retry.",
          file=sys.stderr, flush=True)
    original = plan["host"]["available"]
    wait_for_headroom(original)
    options = copy.copy(args)
    options.build_policy, options.max_actions, options.retry_on_pressure = "conservative", 1, False
    retry = build_policy.plan(args.project.resolve(strict=True), args.engine, options,
                              plan["kind"], plan["targets"])
    build_policy.require(retry)
    if (retry["host"]["available"] < original or build_policy.indicators(retry["host"])
            or retry["host"]["version"] != plan["host"]["version"]):
        raise ValueError("Resource or engine conditions changed. Retry withheld.")
    retry["retry_of"] = previous
    return attempt(retry)
