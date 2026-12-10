"""Interpret exact tests and dot-separated test groups in a fresh UE report."""
from collections import Counter


def summarize(report, name):
    tests = report["tests"]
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
    return {"status": status, "cases": cases, "counts": dict(Counter(case["status"] for case in cases))}


def verdict(report, name):
    return summarize(report, name)["status"]
