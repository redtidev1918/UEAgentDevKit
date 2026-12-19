"""Interpret exact tests and dot-separated test groups in a fresh UE report."""
from collections import Counter


def validate_expected(expected, name):
    """The manifest lists exact names under the selector, never a discovery result."""
    if not isinstance(expected, list) or not expected:
        raise ValueError("--expect-tests requires a nonempty JSON array of exact test paths")
    for path in expected:
        if (not isinstance(path, str) or any(not p or p != p.strip() for p in path.split("."))
                or any(c in path for c in "*?\r\n\0") or not path.isprintable()
                or not (path == name or path.startswith(name + "."))):
            raise ValueError(f"Expected an exact test path under {name!r}, got {path!r}")
    if len(set(expected)) != len(expected):
        raise ValueError("--expect-tests must not contain duplicate test paths")
    return expected


def unverified(reason):
    return {"status": "UNVERIFIED", "reasons": [reason]}


def summarize(report, name, *, expected=None, artifact=None, strict_identity=False):
    tests = report["tests"]
    if not isinstance(tests, list) or any(not isinstance(row, dict) or
            not isinstance(row.get("fullTestPath"), str) or not isinstance(row.get("state"), str)
            for row in tests):
        raise ValueError("Expected a UE tests array with fullTestPath and state strings")
    selected = [case for case in tests if case["fullTestPath"] == name
                or case["fullTestPath"].startswith(name + ".")]
    paths = Counter(case["fullTestPath"] for case in selected)
    cases = []
    for case in selected:
        path, state = case["fullTestPath"], case["state"]
        status = {"Success": "PASS", "Fail": "FAIL", "Skipped": "SKIPPED"}.get(state, "ERROR")
        if paths[path] > 1 and status != "FAIL":
            status = "ERROR"
        cases.append({"fullTestPath": path, "state": state, "status": status})

    def outcome(rows):
        if not rows:
            return "NOT_RUN"
        if any(r["state"] == "Fail" for r in rows):
            return "FAIL"
        if (any(r["state"] != "Success" for r in rows)
                or len({r["fullTestPath"] for r in rows}) != len(rows)):
            return "ERROR"
        return "PASS"

    selected_status, report_status = outcome(selected), outcome(tests)
    status = selected_status if report_status == "PASS" else report_status
    if not isinstance(artifact, dict) or artifact.get("status") not in ("VERIFIED", "STALE", "UNVERIFIED"):
        artifact = unverified("No strict artifact evidence supplied")
    final = status
    if status == "PASS" and (artifact["status"] == "STALE" or
                             (strict_identity and artifact["status"] != "VERIFIED")):
        final = artifact["status"]
    result = dict(status=final, raw_status=status, cases=cases, artifact=artifact,
                  selected_status=selected_status, report_status=report_status,
                  failures=[row for row in tests if row["state"] == "Fail"],
                  strict_identity=strict_identity, counts=dict(Counter(case["status"] for case in cases)))
    if expected is None:
        return result

    required = validate_expected(expected, name)
    states = {row["fullTestPath"]: row["state"] for row in selected}
    coverage = dict(expected=required, completed=[], missing=[], skipped=[], unfinished=[], duplicates=[])
    for path in required:
        if not paths[path]:
            coverage["missing"].append(path)
        elif paths[path] > 1:
            coverage["duplicates"].append(path)
        elif states[path] in ("Success", "Fail"):
            coverage["completed"].append(path)
        elif states[path] == "Skipped":
            coverage["skipped"].append(path)
        else:
            coverage["unfinished"].append(path)
    complete = len(coverage["completed"]) == len(required)
    coverage["status"] = "COMPLETE" if complete else "INCOMPLETE"
    if status != "FAIL" and not complete:
        final = "NOT_RUN" if len(coverage["missing"]) == len(required) else "INCOMPLETE"
    return dict(result, status=final, completeness=coverage)


def verdict(report, name, *, expected=None, artifact=None, strict_identity=False):
    return summarize(report, name, expected=expected, artifact=artifact, strict_identity=strict_identity)["status"]
