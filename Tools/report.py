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


def summarize(report, name, *, expected=None, artifact=None):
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

    if not selected:
        status = "NOT_RUN"
    elif any(case["state"] == "Fail" for case in tests):
        status = "FAIL"
    elif any(case["status"] != "PASS" for case in cases) or any(case["state"] != "Success" for case in tests):
        status = "ERROR"
    else:
        status = "PASS"
    result = {"status": status, "cases": cases, "counts": dict(Counter(case["status"] for case in cases))}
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
    if not isinstance(artifact, dict) or artifact.get("status") not in ("VERIFIED", "STALE", "UNVERIFIED"):
        artifact = unverified("No valid artifact evidence supplied")
    failures = [row for row in tests if row["state"] == "Fail"]
    if failures:
        final = "FAIL"
    elif len(coverage["missing"]) == len(required):
        final = "NOT_RUN"
    elif not complete:
        final = "INCOMPLETE"
    elif status != "PASS":
        final = status
    elif artifact["status"] != "VERIFIED":
        final = artifact["status"]
    else:
        final = "PASS"
    return dict(result, raw_status=status, status=final, completeness=coverage, artifact=artifact,
                failures=failures)


def verdict(report, name, *, expected=None, artifact=None):
    return summarize(report, name, expected=expected, artifact=artifact)["status"]
