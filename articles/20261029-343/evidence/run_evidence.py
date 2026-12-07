#!/usr/bin/env python3
"""myshell 的证据采集：管道 / 重定向 / 退出码 / fork+exec 延迟 / 管道吞吐 / 信号。"""
import os, sys, time, subprocess, signal, resource

HERE = os.path.dirname(os.path.abspath(__file__))
SHELL = [sys.executable, os.path.join(HERE, "myshell.py")]

def run(cmd, **kw):
    return subprocess.run(SHELL + ["-c", cmd], capture_output=True, text=True, timeout=30, **kw)

def section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)

# 1. 管道正确性
section("1. 管道：echo | tr | sort")
r = run("echo 'banana apple cherry' | tr ' ' '\\n' | sort")
print("stdout:", repr(r.stdout))
print("rc:", r.returncode)

# 2. 多级管道
section("2. 三级管道：seq 1 10 | grep 5 | wc -l")
r = run("seq 1 10 | grep 5 | wc -l")
print("stdout:", repr(r.stdout), "rc:", r.returncode)

# 3. 重定向
section("3. 重定向 > 与 <")
out = "/tmp/ev_out.txt"; inp = "/tmp/ev_in.txt"
open(inp, "w").write("line1\nline2\nline3\n")
r = run(f"cat < {inp} > {out}")
print("rc:", r.returncode, "文件内容:", repr(open(out).read()))
r = run(f"echo appended >> {out}")
print("追加后:", repr(open(out).read()))

# 4. 命令不存在退出码
section("4. 命令不存在 → 127")
r = run("no_such_cmd_xyz")
print("stderr:", r.stderr.strip(), "rc:", r.returncode)

# 5. fork+exec 延迟
section("5. fork+exec 延迟（外部命令 /bin/true）")
N = 200
t0 = time.perf_counter()
for _ in range(N):
    subprocess.run(SHELL + ["-c", "/bin/true"], capture_output=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
dt = time.perf_counter() - t0
print(f"{N} 次 shell 启动 + fork/exec: {dt:.3f}s, 平均 {dt/N*1000:.2f} ms/次")

# 6. 管道吞吐
section("6. 管道吞吐：dd 8MB | wc -c")
r = run("dd if=/dev/zero bs=1M count=8 2>/dev/null | wc -c")
print("stdout:", r.stdout.strip())

# 7. 后台作业
section("7. 后台作业 &")
r = run("sleep 0.2 &")
print("stdout:", repr(r.stdout), "rc:", r.returncode)

print("\nDONE")
