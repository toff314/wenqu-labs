#!/usr/bin/env python3
# lab-03: Goal-Driven 的正确打开方式 —— 先写失败测试复现 bug，再修（红→绿）
# 场景：重复分数排序不稳定（源自仓库 EXAMPLES.md 想表达但没有表达出来的 bug）
import subprocess, sys, tempfile, os, textwrap

TEST = textwrap.dedent('''
    import importlib, sys
    mod = importlib.import_module("solution")

    def test_duplicate_scores_are_deterministic():
        """EXAMPLES.md 声称：重复分数时排序结果不稳定/不符合预期"""
        scores = [
            {"name": "Alice", "score": 100},
            {"name": "Bob", "score": 100},
            {"name": "Charlie", "score": 90},
        ]
        results = [tuple(x["name"] for x in mod.sort_scores(scores)) for _ in range(50)]
        assert len(set(results)) == 1, f"50 次运行出现 {len(set(results))} 种顺序: {set(results)}"
''')

BUGGY = "def sort_scores(scores):\n    # buggy: 只按分数倒序，同分顺序取决于输入与排序稳定性\n    return sorted(scores, key=lambda x: -x['score'])\n"
# buggy 版在 CPython 中其实稳定——真正能让测试失败的是随机打乱 tie 的实现：
BUGGY = "import random\ndef sort_scores(scores):\n    r = sorted(scores, key=lambda x: -x['score'])\n    random.shuffle(r)  # 模拟 LLM 生成的非确定性实现\n    return r\n"
FIXED = "def sort_scores(scores):\n    return sorted(scores, key=lambda x: (-x['score'], x['name']))\n"

def run_pytest(solution_src, label):
    base = "/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261102/385/labs/lab-03/tmp"
    os.makedirs(base, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as d:
        open(os.path.join(d, "solution.py"), "w").write(solution_src)
        open(os.path.join(d, "test_sort.py"), "w").write(TEST)
        p = subprocess.run([sys.executable, "-m", "pytest", "-q",
                            "test_sort.py"], cwd=d, capture_output=True, text=True)
        out = (p.stdout + p.stderr).strip().splitlines()
        tail = "\n".join(out[-3:])
        print(f"--- {label} ---")
        print(tail)
        print(f"exit_code={p.returncode}\n")
        return p.returncode

rc_red = run_pytest(BUGGY, "红灯： buggy 实现（Goal-Driven 的第一步：先复现）")
rc_green = run_pytest(FIXED, "绿灯： 修复后实现（确定性 tie-break）")
assert rc_red != 0, "预期 buggy 版测试失败"
assert rc_green == 0, "预期修复版测试通过"
print("=> 红→绿闭环成立：success criteria（50 次运行唯一顺序）让 loop 可以自动终止。")
