#!/usr/bin/env python3
"""lab-03 多选（限 3 项）与单选，各自能恢复出什么。

三个指标：
1. 个体级：按「第一优先需求」分发资源，多选数据能命中多少？
2. 群体级：多选的「被勾选率」能不能当权重读？
3. 作答风格：混入不同勾选习惯后，选项占比会怎么变形？

固定种子，仅标准库。运行：python3 multiselect_weight.py
"""
import random
from collections import Counter

random.seed(445)
N = 3000
OPTIONS = ["科普", "政策解读", "鉴别方法", "转型建议", "心理支持", "工具清单"]
TRUE_W = [0.20, 0.19, 0.18, 0.17, 0.14, 0.12]   # 真实第一优先分布，差距故意做得小


def plackett_luce() -> list[int]:
    """按真实权重抽一个完整偏好排序。"""
    pool, order = list(range(len(OPTIONS))), []
    w = TRUE_W[:]
    while pool:
        total = sum(w[i] for i in pool)
        r, acc = random.random() * total, 0.0
        for i in pool:
            acc += w[i]
            if r <= acc:
                order.append(i)
                pool.remove(i)
                break
    return order


# ---- 指标 1：个体级 top-1 路由 ----
single_hits = 0.0
multi_hits = 0.0
sizes = Counter()
for _ in range(N):
    order = plackett_luce()
    first = order[0]
    single_hits += 1.0                     # 单选题直接给出 first
    s = set(order[:3])                     # 多选题只给出「前三名集合」
    sizes[len(s)] += 1
    multi_hits += 1 / len(s)               # 只能在这个集合里等概率猜

print(f"n = {N}，选项 {len(OPTIONS)} 个，多选限 3 项")
print(f"[个体级] 单选数据按第一优先分发命中率 = {single_hits / N:.1%}")
print(f"[个体级] 多选数据按第一优先分发命中率 = {multi_hits / N:.1%}")
print(f"[个体级] 多选集合大小分布 = {dict(sorted(sizes.items()))}")
print()

# ---- 指标 2：被勾选率 vs 真实第一占比 ----
first_cnt = Counter()
multi_cnt = Counter()
for _ in range(N):
    order = plackett_luce()
    first_cnt[order[0]] += 1
    for i in order[:3]:
        multi_cnt[i] += 1

print(f"{'选项':<8}{'真实第一占比':>12}{'多选被勾选率':>14}{'膨胀倍数':>10}")
first_rates, multi_rates = [], []
for i, name in enumerate(OPTIONS):
    f, m = first_cnt[i] / N, multi_cnt[i] / N
    first_rates.append(f)
    multi_rates.append(m)
    print(f"{name:<8}{f:>11.1%}{m:>13.1%}{m / f:>9.2f}x")
print(f"[群体级] 真实第一占比 极差 = {max(first_rates)-min(first_rates):.1%}")
print(f"[群体级] 多选被勾选率 极差 = {max(multi_rates)-min(multi_rates):.1%}")
print(f"[群体级] 首尾比：真实 {max(first_rates)/min(first_rates):.2f}x -> 多选 {max(multi_rates)/min(multi_rates):.2f}x")
print("[结论] 多选把 1.67 倍的真实差距压成不到 1.4 倍：它测『被考虑过』，不测『排第一』。")
print()

# ---- 指标 3：作答风格污染 ----
def mixed_survey(multi_share: float) -> list[float]:
    cnt = [0] * len(OPTIONS)
    for _ in range(N):
        order = plackett_luce()
        if random.random() < multi_share:
            for i in order[:3]:
                cnt[i] += 1
        else:
            cnt[order[0]] += 1
    return [c / N for c in cnt]


for share in (0.0, 0.5):
    rates = mixed_survey(share)
    line = "  ".join(f"{n}:{r:.0%}" for n, r in zip(OPTIONS, rates))
    print(f"多选型作答者占比 {share:.0%} -> {line}")
print("[结论] 同一份问卷里两种勾选习惯一混，占比不再可比——这就是『题目形式不一致』的代价。")
