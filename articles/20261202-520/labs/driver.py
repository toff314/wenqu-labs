import subprocess, time, os, signal, sys

def run(cmd, label, kill_wait=1.0, max_wait=6.0):
    t0 = time.time()
    print(f"\n=== {label} ===", flush=True)
    print("CMD:", " ".join(cmd), flush=True)
    p = subprocess.Popen(cmd, start_new_session=True)
    time.sleep(kill_wait)
    print(f"[driver] kill -TERM {p.pid} (only this pid, like runtime -> PID1) at t={time.time()-t0:.2f}s", flush=True)
    try:
        os.kill(p.pid, signal.SIGTERM)
    except ProcessLookupError:
        print("[driver] target already gone", flush=True)
    try:
        rc = p.wait(timeout=max_wait)
        print(f"[driver] TOP exit rc={rc} at t={time.time()-t0:.2f}s  ({'graceful/quick' if time.time()-t0 < max_wait-0.1 else ''})", flush=True)
    except subprocess.TimeoutExpired:
        print(f"[driver] TOP STILL ALIVE after {max_wait}s -> grace exhausted, SIGKILL", flush=True)
        try: os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        p.wait()
    # clean any orphans in the group
    try: os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError: pass
