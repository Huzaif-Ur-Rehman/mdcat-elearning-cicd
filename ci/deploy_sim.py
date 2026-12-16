"""Deployment simulator: runs the REAL app as two processes (blue/green) on one machine
and measures user-facing errors during blue-green vs traditional in-place deployments.
Same logic as ci/deploy.sh (Docker), but runnable without Docker for the lab report."""
import json, os, subprocess, sys, threading, time, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BLUE, GREEN = 5001, 5002
state = {"active": BLUE}          # plays the role of the load balancer / router
probe = {"ok": 0, "fail": 0, "stop": False, "t_fail": []}


def start(port, version, **env):
    e = dict(os.environ, PORT=str(port), APP_VERSION=version, PYTHONPATH=str(ROOT),
             **{k: str(v) for k, v in env.items()})
    return subprocess.Popen([sys.executable, "-m", "app.main"], cwd=ROOT, env=e,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def get(port, path, timeout=1):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=timeout) as r:
            return r.status
    except Exception:
        return 0


def wait_healthy(port, tries=12, gap=0.25):
    for i in range(tries):
        if get(port, "/health") == 200:
            return True, i + 1
        time.sleep(gap)
    return False, tries


def user_traffic():
    t0 = time.time()
    while not probe["stop"]:
        ok = get(state["active"], "/api/fee?plan=basic", 0.5) == 200
        probe["ok" if ok else "fail"] += 1
        if not ok:
            probe["t_fail"].append(round(time.time() - t0, 2))
        time.sleep(0.05)


def stop(p):
    if p:
        p.terminate(); p.wait()


def blue_green(new_version, label, **env):
    """returns outcome dict. Blue = stable, Green = candidate."""
    probe.update(ok=0, fail=0, stop=False, t_fail=[]); state["active"] = BLUE
    blue = start(BLUE, "1.0.0"); assert wait_healthy(BLUE)[0]
    th = threading.Thread(target=user_traffic); th.start(); time.sleep(0.5)
    t0 = time.time(); log = []
    green = start(GREEN, new_version, **env)
    healthy, tries = wait_healthy(GREEN)
    log.append(f"green health check: {'PASS' if healthy else 'FAIL'} after {tries} attempt(s)")
    outcome, rollback_s = None, None
    if not healthy:
        stop(green); outcome = "aborted before switch (traffic never left blue)"
    else:
        state["active"] = GREEN; t_switch = time.time(); log.append("traffic switched blue -> green")
        bad = 0
        while time.time() - t_switch < 5:                      # post-switch soak monitor
            bad = bad + 1 if get(GREEN, "/health") != 200 else 0
            if bad >= 3:
                state["active"] = BLUE; rollback_s = round(time.time() - t_switch, 2)
                log.append(f"post-switch monitor: 3 failed checks -> AUTOMATIC ROLLBACK to blue")
                outcome = "rolled back"; break
            time.sleep(0.25)
        else:
            outcome = "success (green is now stable)"
        if outcome != "rolled back": stop(blue)
        else: stop(green)
    time.sleep(0.5); probe["stop"] = True; th.join()
    stop(blue if outcome != "success (green is now stable)" else None); stop(green)
    return dict(scenario=label, strategy="blue-green", version=new_version, outcome=outcome,
                user_requests=probe["ok"] + probe["fail"], failed_requests=probe["fail"],
                rollback_after_switch_s=rollback_s, log=log, total_s=round(time.time() - t0, 1))


def traditional(new_version, label, **env):
    """In-place: stop the old process, start the new one on the same port, no health gate."""
    probe.update(ok=0, fail=0, stop=False, t_fail=[]); state["active"] = BLUE
    old = start(BLUE, "1.0.0"); assert wait_healthy(BLUE)[0]
    th = threading.Thread(target=user_traffic); th.start(); time.sleep(0.5)
    t0 = time.time(); stop(old)
    new = start(BLUE, new_version, **env)
    time.sleep(5)                                 # fixed observation window (no automated check)
    probe["stop"] = True; th.join(); stop(new)
    return dict(scenario=label, strategy="traditional in-place", version=new_version,
                outcome="pipeline reported SUCCESS (no health gate)",
                user_requests=probe["ok"] + probe["fail"], failed_requests=probe["fail"],
                rollback_after_switch_s=None, log=[], total_s=round(time.time() - t0, 1))


if __name__ == "__main__":
    results = [
        blue_green("1.1.0", "A: good release"),
        blue_green("1.2.0", "B: broken release (fails at startup)", BROKEN=1),
        blue_green("1.3.0", "C: latent fault (fails 2 s after start)", DEGRADE_AFTER=2),
        traditional("1.2.0", "D: broken release, traditional deploy", BROKEN=1),
        traditional("1.3.0", "E: latent fault, traditional deploy", DEGRADE_AFTER=2),
    ]
    json.dump(results, open(ROOT / "ci" / "deploy_results.json", "w"), indent=2)
    for r in results:
        print(f"\n[{r['scenario']}] {r['strategy']}  -> {r['outcome']}")
        for l in r["log"]: print("   -", l)
        print(f"   requests={r['user_requests']}  failed={r['failed_requests']}"
              f"  rollback_after_switch={r['rollback_after_switch_s']}")
