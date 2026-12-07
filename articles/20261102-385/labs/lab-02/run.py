#!/usr/bin/env python3
# lab-02: 反直觉发现 —— 教 Goal-Driven 的仓库，自己的示例里 bug 版与修复版逐字相同
import re, sys

EX = "/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261102/385/repo/EXAMPLES.md"
src = open(EX).read()

# 定位 Goal-Driven 节的 Example 3（duplicate scores）
sec = src.split("### Example 3: Test-First Verification")[1]
funcs = re.findall(r"def sort_scores\(scores\):\n(?:\s+[^\n]*\n)*?\s+(return sorted\([^\n]*\))", sec)
print(f"提取到 sort_scores 函数 {len(funcs)} 个")
for i, f in enumerate(funcs, 1):
    body = f.split("return", 1)[1].strip()
    print(f"  版本{i}: return {body}")

if len(funcs) == 2:
    same = funcs[0].split('return',1)[1].strip() == funcs[1].split('return',1)[1].strip()
    print(f"\n逐字相同（忽略标签文案）: {same}")
    print("=> 结论：'❌ 错误示范' 与 '✅ 修复版' 排序逻辑完全一致，")
    print("   且文中所谓 'Run test 10 times -> fails' 的测试在该实现下永远不会失败。")
    print("   一个以 Goal-Driven Execution 为卖点的仓库，自己的示例违反了 Goal-Driven。")
    sys.exit(0 if same else 1)
