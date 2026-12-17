"""Run EVERY lab step locally (no Docker, no GitHub needed) and show the output.

Usage (from the project folder):
    python run_local_demo.py            # full demo (about 2-3 minutes)
    python run_local_demo.py --quick    # skips the slow mutation + benchmark steps

All output is also saved to  local_demo_output.txt  (use it for your report).
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
QUICK = "--quick" in sys.argv
LOG = open(os.path.join(ROOT, "local_demo_output.txt"), "w", encoding="utf-8")
RESULTS = []                      # (step name, ok?)
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
ENV.pop("RECORD_HISTORY", None)   # never write fake failures into ci/test_history.json


def out(text=""):
    print(text, flush=True)
    LOG.write(text + "\n")
    LOG.flush()


def header(title, brief_ref):
    out("")
    out("=" * 78)
    out(f"  {title}    [{brief_ref}]")
    out("=" * 78)


def run(cmd, name, timeout=280):
    """Run a command, stream its output, record pass/fail."""
    out("$ " + " ".join(os.path.relpath(c, ROOT) if os.path.isabs(c) and c != PY else c for c in cmd).replace(PY, "python"))
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        text = (p.stdout or "") + (p.stderr or "")
        ok = p.returncode == 0
    except subprocess.TimeoutExpired:
        text, ok = "TIMED OUT", False
    out(text.rstrip())
    out(f"--> {'OK' if ok else 'FAILED'} ({time.time() - t0:.1f}s)")
    RESULTS.append((name, ok))
    return ok, text


def http(method, url, body=None, raw=None):
    data = raw.encode() if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main():
    out(f"Smart MDCAT E-Learning - local lab demo   (python {sys.version.split()[0]})")

    # 1 ---------------------------------------------------------------- tests
    header("1. Automated tests (PyTest)", "Task 2B")
    run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"], "PyTest suite")

    # 2 ------------------------------------------------------------- coverage
    header("2. Test coverage", "Task 2 / evidence for Task 4")
    ok, _ = run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--cov=app",
                 "--cov-report=term-missing", "--cov-report=xml"], "Coverage")
    cov = "89.0"
    if ok:
        _, text = run([PY, "ci/coverage_pct.py", "coverage.xml"], "Coverage export")
        cov = text.strip().splitlines()[0] if text.strip() else cov

    # 3 ------------------------------------------------------ the live app
    header("3. Run the real application and call its API", "Student Registration + Fee Management")
    port = 5099
    env = dict(ENV, PORT=str(port))
    srv = subprocess.Popen([PY, "-m", "app.main"], cwd=ROOT, env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    try:
        up = False
        for _ in range(30):
            try:
                http("GET", base + "/health")
                up = True
                break
            except Exception:
                time.sleep(0.3)
        if not up:
            out("App did not start -> FAILED")
            RESULTS.append(("Live API", False))
        else:
            good = dict(name="Sara Ahmed", email="sara@example.com", phone="03111234567",
                        fsc_marks=1000, age=19)
            calls = [
                ("GET  /health", "GET", "/health", None, None, 200),
                ("GET  /api/fee?plan=basic&late_days=14  (expect 5200)", "GET",
                 "/api/fee?plan=basic&late_days=14", None, None, 200),
                ("GET  /api/fee?plan=premium&discount=25 (expect 9000)", "GET",
                 "/api/fee?plan=premium&discount=25", None, None, 200),
                ("GET  /api/quiz?subjects=biology,physics&n=3", "GET",
                 "/api/quiz?subjects=biology,physics&n=3", None, None, 200),
                ("POST /api/register  (valid student)", "POST", "/api/register", good, None, 201),
                ("POST /api/register  (same email again -> duplicate)", "POST", "/api/register", good, None, 409),
                ("POST /api/register  (age 5 -> invalid)", "POST", "/api/register", dict(good, email="x@y.com", age=5), None, 400),
                ("POST /api/register  (JSON list instead of object)", "POST", "/api/register", None, "[1, 2]", 400),
            ]
            all_ok = True
            for label, m, path, body, raw, expected in calls:
                status, text = http(m, base + path, body, raw)
                good_call = status == expected
                all_ok &= good_call
                out(f"{label}\n    -> HTTP {status} (expected {expected}) {'OK' if good_call else 'MISMATCH'}\n    {text.strip()}")
            RESULTS.append(("Live API", all_ok))
    finally:
        srv.terminate()
        srv.wait()

    # 4 ------------------------------------------------ test prioritisation
    header("4. Intelligent test prioritisation", "Task 2D")
    for mod in ("app/fees.py", "app/registration.py", "app/quiz.py"):
        run([PY, "ci/prioritize_tests.py", "--changed", mod], f"Prioritise: {mod}")
        out("")

    # 5 ------------------------------------------- AI tests + mutation score
    header("5. AI-generated tests validated by mutation testing", "Task 2C")
    if QUICK:
        out("(skipped with --quick)  show ci/mutation.txt from the project instead")
    else:
        run([PY, "ci/mutation_check.py"], "Mutation testing", timeout=290)

    # 6 ------------------------------------------------------- benchmark
    header("6. Full suite vs prioritised suite (measured)", "Task 4 evidence")
    if QUICK:
        out("(skipped with --quick)  show ci/benchmark.txt from the project instead")
    else:
        run([PY, "ci/benchmark_tests.py"], "Benchmark", timeout=290)

    # 7 -------------------------------- blue-green deploy, health, rollback
    header("7. Blue-Green deployment: health checks + automatic rollback (real app processes)", "Task 3.4-3.6")
    run([PY, "ci/deploy_sim.py"], "Deployment simulation", timeout=290)
    # deploy_sim rewrites its json; keep the tracked results file untouched if you prefer:
    out("(results also saved in ci/deploy_results.json)")

    # 8 -------------------------------------------------- AI risk assessment
    header("8. AI-assisted deployment risk assessment", "Task 3.3")
    if shutil.which("git") is None:
        out("Git is not installed -> this step needs it (it reads the code diff).")
        out("Install Git for Windows from https://git-scm.com/download/win, reopen the terminal, run again.")
        RESULTS.append(("Risk assessment", False))
    else:
        run([PY, "ci/deploy_risk.py", "1.0", cov], "Risk assessment")
        if not os.environ.get("ANTHROPIC_API_KEY"):
            out("(LLM text review needs ANTHROPIC_API_KEY; the weighted risk model above ran without it)")

    # summary -----------------------------------------------------------------
    header("SUMMARY", "")
    for name, ok in RESULTS:
        out(f"  [{'PASS' if ok else 'FAIL'}]  {name}")
    failed = [n for n, ok in RESULTS if not ok]
    out("")
    out("All steps passed - you are ready to push to GitHub." if not failed
        else f"{len(failed)} step(s) need attention: " + ", ".join(failed))
    out(f"\nFull output saved to: {os.path.join(ROOT, 'local_demo_output.txt')}")
    for f in ("coverage.xml", ".coverage"):
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            os.remove(p)


if __name__ == "__main__":
    try:
        main()
    finally:
        LOG.close()
