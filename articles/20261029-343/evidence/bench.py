#!/usr/bin/env python3
"""微基准：fork+exec 与"无 fork 的内置命令"对比；管道吞吐；SIGINT 语义。"""
import os, sys, time, signal

def bench_fork_exec(n=300):
    t0 = time.perf_counter()
    for _ in range(n):
        pid = os.fork()
        if pid == 0:
            signal.signal(signal.SIGINT, signal.SIG_DFL)
            os.execvp("/bin/true", ["/bin/true"])
        os.waitpid(pid, 0)
    return (time.perf_counter() - t0) / n * 1e6

def bench_noop(n=300000):
    t0 = time.perf_counter()
    x = 0
    for _ in range(n):
        x += 1
    return (time.perf_counter() - t0) / n * 1e9, x

def bench_pipe(mb=32):
    data = os.urandom(1024 * 1024)
    r, w = os.pipe()
    pid = os.fork()
    t0 = time.perf_counter()
    if pid == 0:
        os.close(r); signal.signal(signal.SIGINT, signal.SIG_DFL)
        for _ in range(mb):
            os.write(w, data)
        os.close(w); os._exit(0)
    os.close(w)
    total = 0
    while True:
        b = os.read(r, 65536)
        if not b: break
        total += len(b)
    os.close(r); os.waitpid(pid, 0)
    dt = time.perf_counter() - t0
    return dt, total / dt / (1024 * 1024)

print("fork+exec(/bin/true) 平均: %.1f 微秒" % bench_fork_exec())
us, _ = bench_noop()
print("纯用户态自增指令 平均: %.2f 纳秒" % us)
dt, mbps = bench_pipe(32)
print("管道吞吐: %.0f MB/s (32MB / %.3fs)" % (mbps, dt))

# SIGINT 语义：父进程忽略，子进程恢复默认；信号只杀子进程
print("\nSIGINT 语义测试：")
pid = os.fork()
if pid == 0:
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    time.sleep(10)
    os._exit(0)
time.sleep(0.1)          # 确保子进程已进入 sleep
os.kill(pid, signal.SIGINT)   # 模拟 Ctrl+C 送到前台进程组
_, status = os.waitpid(pid, 0)
if os.WIFSIGNALED(status):
    print("子进程被信号 %d 终止 (SIGINT=%d)" % (os.WTERMSIG(status), signal.SIGINT))
print("父进程（模拟 shell）仍然存活: pid=%d" % os.getpid())
