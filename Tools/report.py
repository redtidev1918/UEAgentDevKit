"""Interpret one exact Automation test in a fresh UE report."""
def verdict(report, name):
    tests = report["tests"]
    matched = [case for case in tests if case["fullTestPath"] == name]
    if not matched:
        return "NOT_RUN"
    if any(case["state"] == "Fail" for case in tests):
        return "FAIL"
    if len(matched) == 1 and all(case["state"] == "Success" for case in tests):
        return "PASS"
    return "ERROR"
