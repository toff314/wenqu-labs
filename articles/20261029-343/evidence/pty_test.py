#!/usr/bin/env python3
"""用伪终端驱动交互式 myshell：验证内置命令 cd 改变 shell 自身目录，
以及 Ctrl+C 只杀前台进程、shell 存活。"""
import os, sys, time, select, signal

HERE = os.path.dirname(os.path.abspath(__file__))
SHELL = os.path.join(HERE, "myshell.py")

master, slave = os.openpty()
pid = os.fork()
if pid == 0:
    os.setsid()
    import fcntl, termios
    fcntl.ioctl(slave, termios.TIOCSCTTY, 0)
    os.dup2(slave, 0); os.dup2(slave, 1); os.dup2(slave, 2)
    os.close(master); os.close(slave)
    os.execvp(sys.executable, [sys.executable, SHELL])
os.close(slave)

def read_until(marker, timeout=5.0):
    buf = b""; end = time.time() + timeout
    while time.time() < end:
        r, _, _ = select.select([master], [], [], 0.2)
        if r:
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk: break
            buf += chunk
            if marker.encode() in buf: break
    return buf.decode(errors="replace")

print(">>> 初始提示符:", repr(read_until("$ ")))
os.write(master, b"cd /tmp\n")
print(">>> after cd /tmp:", repr(read_until("$ ")))
os.write(master, b"pwd\n")
print(">>> pwd:", repr(read_until("$ ")))

# Ctrl+C 打断前台 sleep
os.write(master, b"sleep 30\n")
time.sleep(0.3)
os.write(master, b"\x03")     # Ctrl+C
time.sleep(0.3)
read_until("$ ")              # 先吃掉 Ctrl+C 后重新出现的提示符
os.write(master, b"echo alive\n")
out = read_until("$ ")
print(">>> Ctrl+C 后执行 echo alive:", repr(out))

os.write(master, b"exit\n")
os.waitpid(pid, 0)
print(">>> shell 已退出")
