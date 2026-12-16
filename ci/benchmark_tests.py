"""Measure full-suite vs prioritised-suite time for a change to each module."""
import subprocess, sys, time, statistics, json, re
sys.path.insert(0, "ci")
from prioritize_tests import prioritise

def run(files):
    t = time.perf_counter()
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", *files],
                         capture_output=True, text=True).stdout
    n = int(re.search(r"(\d+) passed", out).group(1))
    return time.perf_counter() - t, n

full = ["tests"]
rows = []
for changed in (["app/registration.py"], ["app/fees.py"], ["app/quiz.py"]):
    sel = [r[0] for r in prioritise(changed) if r[1] > 0]
    tf, ts, nf, ns = [], [], 0, 0
    for _ in range(10):
        t, nf = run(full); tf.append(t)
        t, ns = run(sel);  ts.append(t)
    rows.append(dict(changed=changed[0], full_tests=nf, full_s=round(statistics.mean(tf), 2),
                     selected_tests=ns, selected_s=round(statistics.mean(ts), 2)))
json.dump(rows, open("ci/benchmark_results.json", "w"), indent=2)
print(f"{'changed module':22}{'full(tests/s)':>16}{'prioritised(tests/s)':>24}{'time saved':>12}")
for r in rows:
    saved = 100 * (1 - r["selected_s"] / r["full_s"])
    print(f"{r['changed']:22}{str(r['full_tests'])+' / '+str(r['full_s'])+'s':>16}"
          f"{str(r['selected_tests'])+' / '+str(r['selected_s'])+'s':>24}{saved:>11.0f}%")
