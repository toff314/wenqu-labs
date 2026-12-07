#!/usr/bin/env python3
"""lab-03: 三轮协商收敛模拟 —— "三次征求意见 + 逐条反馈"为什么有效
问题：同样的反对人群，有逐条反馈与无反馈的协商，收敛到 3/4 同意各要几轮？
模型（呼应课堂锚点：山东东明县土地流转 70% 不愿 → 20% → 个位数）：
  - N=100 名成员，初始支持率 30%（即 70% 反对）
  - 每轮：提案方公布修订稿；成员按"私人成本 - 被采纳程度"更新态度
  - 有反馈模式：每条反对意见被逐条回应，可吸收的意见有 60% 概率进入修订稿
    -> 提出该意见的成员支持率大幅回升；未被吸收的也获解释，小幅回升
  - 无反馈模式：只改稿不说明，未吸收者支持率下降（觉得被无视）
  - 支持率漂移用二项采样模拟个体，门槛 3/4
运行：python3 lab-03/run.py | tee out.log
"""
import random

random.seed(7)

N = 100
THRESHOLD = 0.75
ABSORB_RATE = 0.60       # 有反馈模式下，可吸收意见进入修订稿的概率
ROUNDS_CAP = 12
TRIALS = 2000

def run(with_feedback):
    support = [0.30] * N          # 初始每人的支持概率 30%
    history = [0.30]
    for rnd in range(1, ROUNDS_CAP + 1):
        new_support = []
        for s in support:
            if with_feedback:
                if random.random() < 0.35:            # 该成员的关切被采纳
                    s = min(0.99, s + random.uniform(0.25, 0.45))
                elif random.random() < 0.25:          # 未被采纳但收到解释
                    s = min(0.99, s + random.uniform(0.05, 0.15))
                else:                                  # 未被采纳且无解释
                    s = max(0.01, s - random.uniform(0.02, 0.10))
            else:
                if random.random() < 0.20:             # 碰巧改到他关心的点
                    s = min(0.99, s + random.uniform(0.15, 0.30))
                else:                                   # 改不到 + 没解释
                    s = max(0.01, s - random.uniform(0.03, 0.12))
            new_support.append(s)
        support = new_support
        yes = sum(1 for s in support if random.random() < s)
        history.append(yes / N)
        if yes / N >= THRESHOLD:
            return rnd, history
    return None, history

print("=" * 72)
print("lab-03  三轮协商收敛模拟（N=%d，初始支持率 30%%，门槛 3/4，%d 次试验）" % (N, TRIALS))
print("=" * 72)
for label, fb in (("有逐条反馈", True), ("无反馈（只改稿）", False)):
    reached = 0
    total_rounds = 0
    final_support_sum = 0.0
    for _ in range(TRIALS):
        rnd, hist = run(fb)
        if rnd is not None:
            reached += 1
            total_rounds += rnd
            final_support_sum += hist[-1]
    pct = reached / TRIALS
    avg_r = total_rounds / reached if reached else float('nan')
    avg_s = final_support_sum / reached if reached else float('nan')
    print(f"{label:<18} 达成 3/4 同意的比例: {pct:>6.1%}"
          + (f"  平均轮数: {avg_r:>4.1f}  终轮支持率: {avg_s:>6.1%}" if reached else "  （未达成）"))
print()
print("示例轨迹（有反馈模式，单次试验的支持率变化）：")
_, hist = run(True)
print("  " + " → ".join(f"{h:.0%}" for h in hist))
