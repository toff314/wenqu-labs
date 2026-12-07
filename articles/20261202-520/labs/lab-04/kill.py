import signal
try:
    signal.signal(signal.SIGKILL, lambda s,f: None)
    print("installed SIGKILL handler (unexpected)")
except (OSError, ValueError) as e:
    print(f"cannot install SIGKILL handler: {type(e).__name__}: {e}")
