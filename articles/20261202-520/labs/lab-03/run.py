import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from driver import run
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
# 修法一：exec 让 shell 被应用替换（仅适用于单条命令）
run(["bash", "-c", f"exec python3 {APP}"], "lab-03 A: exec 替换 shell（无 fork）")
# 修法二：trap 显式转发给子进程
run(["bash", "-c", f"python3 {APP} & pid=$!; trap 'echo [bash] trap TERM, forwarding to $pid; kill -TERM $pid 2>/dev/null' TERM; wait $pid"],
    "lab-03 B: trap 显式转发 SIGTERM 给子进程")
# 反例：trap 空动作 = 忽略信号，最坏
run(["bash", "-c", f"python3 {APP} & pid=$!; trap '' TERM; wait $pid"],
    "lab-03 C: trap '' TERM 忽略信号（最坏写法）", max_wait=4.0)
