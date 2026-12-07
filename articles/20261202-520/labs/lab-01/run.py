import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from driver import run
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
run(["bash", "-c", f"python3 {APP}"], "lab-01 A: bash -c 'python3 app.py'  (NO exec)")
run(["bash", "-c", f"exec python3 {APP}"], "lab-01 B: bash -c 'exec python3 app.py'  (exec replaces shell)")
