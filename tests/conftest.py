import json, os, pytest

HISTORY = os.path.join(os.path.dirname(__file__), "..", "ci", "test_history.json")


def pytest_runtest_logreport(report):
    """Record per-test-file pass/fail counts so the prioritizer can learn from history."""
    if report.when != "call" or os.environ.get("RECORD_HISTORY") != "1":
        return
    f = report.nodeid.split("::")[0]
    data = json.load(open(HISTORY)) if os.path.exists(HISTORY) else {}
    rec = data.setdefault(f, {"runs": 0, "failures": 0})
    rec["runs"] += 1
    rec["failures"] += int(report.failed)
    json.dump(data, open(HISTORY, "w"), indent=2)
