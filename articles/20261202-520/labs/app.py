import os, signal, sys, time

def handler(signum, frame):
    print(f"[app {os.getpid()}] GOT SIGTERM -> graceful shutdown", flush=True)
    time.sleep(0.2)
    print(f"[app {os.getpid()}] graceful done, exit 0", flush=True)
    sys.exit(0)

signal.signal(signal.SIGTERM, handler)
print(f"[app {os.getpid()}] started pid={os.getpid()} ppid={os.getppid()}", flush=True)
while True:
    time.sleep(0.1)
