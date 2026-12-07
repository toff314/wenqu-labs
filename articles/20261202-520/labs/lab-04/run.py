import subprocess, time, os, signal, sys
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")

def run(cmd, label, mode, kill_wait=1.0, max_wait=5.0):
    t0=time.time(); print(f"\n=== {label} ===", flush=True); print("CMD:", " ".join(cmd), flush=True)
    p = subprocess.Popen(cmd, start_new_session=True)
    time.sleep(kill_wait)
    if mode=="pid":
        print(f"[driver] SIGTERM -> PID {p.pid} (container runtime way)", flush=True); os.kill(p.pid, signal.SIGTERM)
    else:
        print(f"[driver] SIGTERM -> process GROUP {-p.pid} (terminal Ctrl-C way)", flush=True); os.killpg(p.pid, signal.SIGTERM)
    try:
        rc=p.wait(timeout=max_wait); print(f"[driver] top exit rc={rc} t={time.time()-t0:.2f}s", flush=True)
    except subprocess.TimeoutExpired:
        print(f"[driver] top STILL ALIVE after {max_wait}s -> SIGKILL", flush=True)
    try: os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError: pass

# A: 只发给 PID1（shell 必须 fork 的写法，重定向）→ 子进程收不到
run(["bash","-c",f"python3 {APP} >> {os.path.dirname(os.path.abspath(__file__))}/a.log 2>&1"],
    "lab-04 A: SIGTERM 只发 PID1（shell fork 后）", "pid")
# B: 发给整个进程组（终端 Ctrl-C 的方式）→ 子进程收到
run(["bash","-c",f"python3 {APP} >> {os.path.dirname(os.path.abspath(__file__))}/b.log 2>&1"],
    "lab-04 B: SIGTERM 发整个进程组（终端方式）", "group")
