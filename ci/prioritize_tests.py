"""Intelligent test selection + prioritisation.
score = 100*(test imports a changed module directly)
      +  50*(test reaches a changed module through dependencies)
      +  40*historical failure rate of that test file
Tests with score 0 are deferred to the nightly full run.
Any change outside app/ (Dockerfile, requirements, CI files) => run everything (safe fallback)."""
import ast, json, os, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
HISTORY = ROOT / "ci" / "test_history.json"


def imports_of(path):
    tree = ast.parse(path.read_text())
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("app"):
            mods.add(n.module.replace(".", "/") + ".py")
        elif isinstance(n, ast.Import):
            mods |= {a.name.replace(".", "/") + ".py" for a in n.names if a.name.startswith("app")}
    return mods


def transitive(mod, seen=None):
    seen = seen or set()
    p = ROOT / mod
    if mod in seen or not p.exists():
        return seen
    seen.add(mod)
    for m in imports_of(p):
        transitive(m, seen)
    return seen


def changed_files(argv):
    if "--changed" in argv:
        return argv[argv.index("--changed") + 1:]
    out = subprocess.run(["git", "diff", "--name-only", "HEAD~1", "HEAD"],
                         capture_output=True, text=True, cwd=ROOT).stdout
    return out.split()


def prioritise(changed):
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else {}
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    if any(not c.startswith("app/") and not c.startswith("tests/") for c in changed):
        return [(str(t.relative_to(ROOT)), 999, "non-app change -> run all") for t in tests]
    ranked = []
    for t in tests:
        rel = str(t.relative_to(ROOT))
        direct = imports_of(t)
        reach = set().union(*[transitive(m) for m in direct]) if direct else set()
        score, why = 0, []
        if rel in changed:
            score += 100; why.append("test file itself changed")
        if direct & set(changed):
            score += 100; why.append("imports changed module")
        elif reach & set(changed):
            score += 50; why.append("depends on changed module")
        h = history.get(rel)
        if h and h["runs"]:
            rate = h["failures"] / h["runs"]
            if score and rate:
                score += round(40 * rate, 1); why.append(f"past failure rate {rate:.0%}")
        ranked.append((rel, score, ", ".join(why) or "unaffected"))
    return sorted(ranked, key=lambda r: -r[1])


if __name__ == "__main__":
    ch = changed_files(sys.argv)
    ranked = prioritise(ch)
    print("Changed:", ch)
    for rel, sc, why in ranked:
        print(f"  {'RUN ' if sc else 'SKIP'} {sc:6} {rel:45} {why}")
    selected = [r[0] for r in ranked if r[1] > 0]
    if "--run" in sys.argv:
        sys.exit(subprocess.call([sys.executable, "-m", "pytest", "-q", *selected], cwd=ROOT))
    print("SELECTED=" + " ".join(selected))
