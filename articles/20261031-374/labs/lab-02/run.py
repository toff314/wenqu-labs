#!/usr/bin/env python3
"""lab-02: 决策稳定性蒙特卡洛 —— 简单多数 vs 超级多数的"后悔率"
问题：意见随时间漂移时，51% 通过的决定有多容易被翻案？3/4 呢？
模型：N=60 名成员，真实支持率围绕初始值做随机游走（每期漂移 ±3pp），
      每期按当前意愿投一次票；某期通过后，观察后续 8 期内被否决的比例。
运行：python3 lab-02/run.py | tee out.log
"""
import random

random.seed(42)  # 固定种子，可复现

N = 60
DRIFT = 0.03     # 每期意见漂移幅度（3 个百分点）
PERIODS_AFTER = 8
TRIALS = 4000

def trial(p_init, threshold):
    support = p_init
    for t in range(60):
        support = min(0.98, max(0.02, support + random.uniform(-DRIFT, DRIFT)))
        yes = random.binomialvariate(N, support) if hasattr(random, 'binomialvariate') \
              else sum(1 for _ in range(N) if random.random() < support)
        if yes / N >= threshold:  # 本期通过
            # 观察后续 PERIODS_AFTER 期内是否被翻案（反对票达到否决线）
            veto_line = N - math_ceil(threshold * N) + 1
            for _ in range(PERIODS_AFTER):
                support = min(0.98, max(0.02, support + random.uniform(-DRIFT, DRIFT)))
                no = sum(1 for _ in range(N) if random.random() >= support)
                if no >= veto_line:
                    return True  # 被翻案 = 后悔
            return False
    return None  # 从未通过

def math_ceil(x):
    import math
    return math.ceil(x - 1e-9)

print("=" * 72)
print("lab-02  决策稳定性蒙特卡洛（N=%d，漂移 ±%.0fpp，通过后观察 %d 期，%d 次试验）"
      % (N, DRIFT*100, PERIODS_AFTER, TRIALS))
print("=" * 72)
print(f"{'初始支持率':>10}{'门槛 1/2 后悔率':>18}{'门槛 2/3 后悔率':>18}{'门槛 3/4 后悔率':>18}")
for p_init in (0.55, 0.60, 0.65, 0.70, 0.75, 0.80):
    row = f"{p_init:>10.0%}"
    for th in (0.50, 2/3, 0.75):
        flips = passed = 0
        for _ in range(TRIALS):
            r = trial(p_init, th)
            if r is not None:
                passed += 1
                flips += r
        row += f"{flips/passed:>18.1%}" if passed else f"{'n/a':>18}"
    print(row)
print()
print("结论读法：后悔率 = 通过后 8 期之内被否决的占比；值越低，决策越不可逆。")
