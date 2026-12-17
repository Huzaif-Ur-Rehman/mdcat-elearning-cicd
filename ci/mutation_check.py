"""Tiny mutation test: inject known bugs, see which suite catches them.
Used to VALIDATE the AI-generated tests with evidence, not opinion."""
import subprocess, sys, shutil, pathlib, json, os

SRC = pathlib.Path("app/registration.py")
MUTANTS = [
    ("age lower bound 16->15",      "age < 16", "age < 15"),
    ("age upper bound 30->31",      "age > 30", "age > 31"),
    ("marks upper bound 1100->1101","marks > MAX_FSC_MARKS", "marks > MAX_FSC_MARKS + 1"),
    ("marks lower bound <0 -> <=0", "marks < 0 or", "marks <= 0 or"),
    ("NaN check removed",           "math.isnan(marks) or ", ""),
    ("bool accepted as age",        "isinstance(age, bool) or ", ""),
    ("bool accepted as marks",      "isinstance(marks, bool) or ", ""),
    ("phone regex loosened",        r"03[0-9]{9}|\+923[0-9]{9}", r"03[0-9]{8,10}|\+923[0-9]{9}"),
    ("name min length 2->1",        r"{1,49}", r"{0,49}"),
    ("email not lower-cased",       "email.strip().lower()", "email.strip()"),
]
BASE = ["tests/test_registration.py"]
AI = ["tests/test_registration_ai_generated.py"]


def run(files):
    env = {k: v for k, v in os.environ.items() if k != "RECORD_HISTORY"}  # mutants are NOT real failures
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *files],
                          capture_output=True, env=env).returncode != 0   # True = killed


orig = SRC.read_text()
res = []
try:
    for name, old, new in MUTANTS:
        assert old in orig, name
        SRC.write_text(orig.replace(old, new, 1))
        res.append(dict(mutant=name, killed_by_baseline=run(BASE),
                        killed_by_baseline_plus_ai=run(BASE + AI)))
finally:
    SRC.write_text(orig)
json.dump(res, open("ci/mutation_results.json", "w"), indent=2)
for r in res:
    print(f"{r['mutant']:34} baseline={'KILLED' if r['killed_by_baseline'] else 'survived':8} "
          f"baseline+AI={'KILLED' if r['killed_by_baseline_plus_ai'] else 'survived'}")
kb = sum(r["killed_by_baseline"] for r in res)
ka = sum(r["killed_by_baseline_plus_ai"] for r in res)
print(f"\nMutation score: baseline {kb}/{len(res)} ({100*kb//len(res)}%)  "
      f"baseline+AI {ka}/{len(res)} ({100*ka//len(res)}%)")
