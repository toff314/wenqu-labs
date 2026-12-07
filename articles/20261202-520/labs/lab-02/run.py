import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from driver import run
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.log")
# 强制 bash 必须 fork 的三种写法
run(["bash", "-c", f"python3 {APP} >> {LOG} 2>&1"], "lab-02 A: bash -c 'app >> app.log 2>&1'  (redirect forces fork)")
run(["bash", "-c", f"python3 {APP}; echo done"], "lab-02 B: bash -c 'app; echo done'  (multi command)")
run(["bash", "-c", f"python3 {APP} & wait"], "lab-02 C: bash -c 'app & wait'  (background + wait)")
