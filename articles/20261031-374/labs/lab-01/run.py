#!/usr/bin/env python3
"""lab-01: 表决门槛的数学 —— 阻挡少数 / 翻转边际 / 否决强度
问题：1/2、2/3、3/4、4/5 门槛各自保护谁？多出的边际买的是什么？
运行：python3 lab-01/run.py | tee out.log
"""
import math

THRESHOLDS = [
    ("简单多数 1/2", 0.50),
    ("特别多数 2/3", 2/3),
    ("超级多数 3/4", 0.75),
    ("接近全体 4/5", 0.80),
]

N = 100  # 假设表决权总数 100（百分比思维）

def ceil_pct(p, n=N):
    # 通过所需的最少赞成票（含边界：>= 门槛）
    return math.ceil(p * n - 1e-9)

print("=" * 78)
print("lab-01  表决门槛的数学（N=%d 个表决权）" % N)
print("=" * 78)
hdr = f"{'门槛':<14}{'通过需赞成':>10}{'阻挡少数(反对即否决)':>22}{'翻转边际':>10}{'否决强度*':>12}"
print(hdr)
print("-" * 78)
for name, p in THRESHOLDS:
    yes_need = ceil_pct(p)
    block = N - yes_need + 1          # 反对票达到这个数即可阻止通过
    flip = yes_need - (N - yes_need)  # 需要从反对阵营翻转多少票
    # 否决强度：阻挡少数占比越小，少数的否决权越强（block/N 越小越强）
    veto_power = (N - block + 1) / N
    print(f"{name:<14}{yes_need:>10}{block:>22}{flip:>10}{veto_power:>11.0%}")

print()
print("* 否决强度 = 通过所需赞成票占比，即'少数必须争取到多少人才挡得住'的倒数视角")
print()
# 关键对比：2/3 → 3/4 多买的边际
yes_23 = ceil_pct(2/3); yes_34 = ceil_pct(0.75)
print(f"从 2/3 提到 3/4：通过所需赞成票 {yes_23} → {yes_34}（+{yes_34-yes_23} 票）")
print(f"  阻挡少数 {N-yes_23+1} → {N-yes_34+1}：反对阵营只需 {N-yes_34+1} 人联合即可否决")
print(f"  即 3/4 把'受保护的少数'规模从 {N-yes_23+1}% 扩大到 {N-yes_34+1}%（+8pp）")
print()
# 验证：3/4 下 26 人反对即可否决（75:25 正好踩线通过）
for test_no in (25, 26):
    yes = N - test_no
    verdict = "通过" if yes >= yes_34 else "否决"
    note = "（踩线）" if yes == yes_34 else ""
    print(f"验证：3/4 门槛下 {test_no} 人反对、{yes} 人赞成 -> {verdict}{note}"
          f"（赞成 {yes}% {'>=' if yes >= yes_34 else '<'} 75%）")
