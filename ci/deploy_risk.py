"""AI-assisted deployment risk assessment.
A transparent weighted model scores a release from (a) the code change, (b) test
results and (c) previous deployment failures. In production an LLM then turns the
numbers + diff into a human-readable review (llm_review below, needs ANTHROPIC_API_KEY)."""
import json, os, subprocess, sys, pathlib, re, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HIST = ROOT / "ci" / "deploy_history.json"


def diff_stats(base="HEAD~1"):
    out = subprocess.run(["git", "diff", "--shortstat", base, "HEAD"], capture_output=True,
                         text=True, cwd=ROOT).stdout
    files = int((re.search(r"(\d+) file", out) or [0, 0])[1])
    lines = sum(int(x) for x in re.findall(r"(\d+) (?:insertion|deletion)", out))
    names = subprocess.run(["git", "diff", "--name-only", base, "HEAD"], capture_output=True,
                           text=True, cwd=ROOT).stdout.split()
    return files, lines, names


def score(files, lines, names, pass_rate, coverage, past_fail_rate):
    s = 0.0
    s += min(lines / 400, 1) * 25                      # size of change
    s += min(files / 10, 1) * 10                       # blast radius
    cfg = any(n in ("Dockerfile", "requirements.txt") or n.startswith(".github") for n in names)
    s += 15 if cfg else 0                              # config/infra change
    s += (1 - pass_rate) * 100 * 0.30                  # failing tests
    s += max(0, (80 - coverage)) / 80 * 10             # low coverage
    s += past_fail_rate * 100 * 0.40                   # deployment history
    return round(min(s, 100), 1), cfg


def level(sc):
    if sc < 30: return "LOW", "Blue-Green, automatic switch after health check"
    if sc < 60: return "MEDIUM", "Blue-Green, extended post-switch soak monitoring"
    return "HIGH", "Canary 10% -> 50% -> 100% with manual approval"


def llm_review(summary):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return "(LLM review skipped: no ANTHROPIC_API_KEY set)"
    body = json.dumps({"model": os.environ.get("LLM_MODEL", "claude-sonnet-5-5"), "max_tokens": 400,
                       "messages": [{"role": "user", "content":
                       "You are a release engineer. Given this release data, list the top 3 "
                       "deployment risks and one mitigation each:\n" + json.dumps(summary)}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", body, {
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))["content"][0]["text"]
    except Exception as e:                      # an LLM outage must never break the pipeline
        return f"(LLM review unavailable: {type(e).__name__})"


def past_failure_rate():
    h = json.loads(HIST.read_text()) if HIST.exists() else []
    return (sum(1 for d in h if d["outcome"] != "success") / len(h)) if h else 0.0


if __name__ == "__main__":
    pass_rate = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    coverage = float(sys.argv[2]) if len(sys.argv) > 2 else 80.0
    files, lines, names = diff_stats()
    sc, cfg = score(files, lines, names, pass_rate, coverage, past_failure_rate())
    lv, strat = level(sc)
    summary = dict(files=files, lines=lines, config_change=cfg, test_pass_rate=pass_rate,
                   coverage=coverage, past_failure_rate=past_failure_rate(),
                   risk_score=sc, risk_level=lv, strategy=strat)
    print(json.dumps(summary, indent=2))
    print("LLM review:", llm_review(summary))
