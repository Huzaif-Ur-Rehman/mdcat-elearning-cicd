"""Append the outcome of a deployment to ci/deploy_history.json.
The risk model (ci/deploy_risk.py) reads this file, so every real deploy makes the
next risk assessment better informed.   Usage: python ci/record_deploy.py <version> <job-status>"""
import json
import pathlib
import sys

HIST = pathlib.Path(__file__).resolve().parent / "deploy_history.json"
version, status = sys.argv[1], sys.argv[2]
history = json.loads(HIST.read_text()) if HIST.exists() else []
history.append({"version": version, "strategy": "blue-green",
                "outcome": "success" if status == "success" else "failed_or_rolled_back"})
HIST.write_text(json.dumps(history, indent=2) + "\n")
print(f"recorded {version}: {history[-1]['outcome']}")
