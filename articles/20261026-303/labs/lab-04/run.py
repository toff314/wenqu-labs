"""Lab 04: 配分函数 Z(x) 到底消掉了什么，以及它没消掉什么。

两个 prompt（x1, x2），各有 8 个候选输出。
1. 由任意奖励 r 和 pi_ref 算出最优策略 pi*，再反解 r_hat = beta*log(pi*/pi_ref) + beta*logZ；
   验证 r_hat 精确等于 r（说明闭式解可逆）。
2. 隐式奖励 r_imp = beta*log(pi*/pi_ref) = r - beta*logZ(x)，只差一个 prompt 级常数。
3. 同一 prompt 内任意两两比较，sigmoid(r_i - r_j) 与 sigmoid(r_imp_i - r_imp_j) 完全相同。
4. 隐式奖励自己的配分函数恒等于 1（因为 sum pi* = 1）——这是“免费的那个 Z”。
5. 跨 prompt 比较会翻车：构造反例 + 随机对照统计排序不一致率。
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.special import logsumexp

np.random.seed(7)
CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def softmax(z):
    return np.exp(z - logsumexp(z))


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


beta = 0.5
K = 8

# prompt 1：一个特别高的奖励拖着长长的尾巴
r1 = np.array([3.0, 1.5, 0.0, 0.1, -0.2, 0.3, -0.5, 0.2])
# prompt 2：整体平缓、没有尖峰
r2 = np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
ref_logits1 = np.zeros(K)
ref_logits2 = np.zeros(K)
pi_ref1 = softmax(ref_logits1)
pi_ref2 = softmax(ref_logits2)


def solve(r, pi_ref, beta):
    logp = np.log(pi_ref) + r / beta
    logZ = logsumexp(logp)
    pi_star = np.exp(logp - logZ)
    r_hat = beta * (np.log(pi_star) - np.log(pi_ref)) + beta * logZ
    r_imp = beta * (np.log(pi_star) - np.log(pi_ref))
    Z_imp = float(np.sum(pi_ref * np.exp(r_imp / beta)))
    return dict(pi_star=pi_star, logZ=float(logZ), r_hat=r_hat,
                r_imp=r_imp, Z_imp=Z_imp)


s1 = solve(r1, pi_ref1, beta)
s2 = solve(r2, pi_ref2, beta)

print(f"numpy {np.__version__} | beta={beta}")
print("=" * 78)
print("1) 闭式解反解：r_hat 是否精确恢复原奖励")
print("-" * 78)
print(f"prompt 1  max|r_hat - r| = {np.max(np.abs(s1['r_hat'] - r1)):.3e}")
print(f"prompt 2  max|r_hat - r| = {np.max(np.abs(s2['r_hat'] - r2)):.3e}")

print()
print("=" * 78)
print("2) 隐式奖励 = 真奖励 - beta*logZ(x)（prompt 级常数）")
print("-" * 78)
print(f"prompt 1  logZ = {s1['logZ']:.6f}   beta*logZ = {beta * s1['logZ']:.6f}")
print(f"prompt 2  logZ = {s2['logZ']:.6f}   beta*logZ = {beta * s2['logZ']:.6f}")
print(f"prompt 1  r - r_imp 的极差 = {np.ptp(r1 - s1['r_imp']):.3e}")
print(f"prompt 2  r - r_imp 的极差 = {np.ptp(r2 - s2['r_imp']):.3e}")

print()
print("=" * 78)
print("3) 同一 prompt 内，两两偏好概率完全一致")
print("-" * 78)
max_diff = 0.0
for i in range(K):
    for j in range(K):
        if i == j:
            continue
        p_true = sigmoid(r1[i] - r1[j])
        p_imp = sigmoid(s1["r_imp"][i] - s1["r_imp"][j])
        max_diff = max(max_diff, abs(p_true - p_imp))
print(f"prompt 1 所有 56 个有序对的 |P_true - P_imp| 最大值 = {max_diff:.3e}")

print()
print("=" * 78)
print("4) 隐式奖励自己的配分函数恒等于 1")
print("-" * 78)
print(f"prompt 1  Z_imp = sum_y pi_ref(y) exp(r_imp(y)/beta) = {s1['Z_imp']:.12f}")
print(f"prompt 2  Z_imp = sum_y pi_ref(y) exp(r_imp(y)/beta) = {s2['Z_imp']:.12f}")
print("推导：pi_ref * exp(r_imp/beta) = pi_ref * pi_star/pi_ref = pi_star，求和即 1。")

print()
print("=" * 78)
print("5) 跨 prompt 比较：排序会翻车（构造反例）")
print("-" * 78)
i1 = 1   # prompt 1 中真实奖励 1.5 的输出
i2 = 0   # prompt 2 中真实奖励 1.0 的输出
print(f"prompt 1 输出 #{i1}: 真实 r={r1[i1]:.2f}, 隐式 r_imp={s1['r_imp'][i1]:.4f}")
print(f"prompt 2 输出 #{i2}: 真实 r={r2[i2]:.2f}, 隐式 r_imp={s2['r_imp'][i2]:.4f}")
print(f"真实排序：prompt1 #{i1} ({r1[i1]:.2f}) > prompt2 #{i2} ({r2[i2]:.2f})")
print(f"隐式排序：prompt1 #{i1} ({s1['r_imp'][i1]:.4f}) < prompt2 #{i2} ({s2['r_imp'][i2]:.4f})  ← 翻转")

print()
print("随机对照：16 个输出（两个 prompt 各 8 个）的真实排序 vs 隐式排序")
all_true = np.concatenate([r1, r2])
all_imp = np.concatenate([s1["r_imp"], s2["r_imp"]])
inv = 0
pairs = 0
for i in range(16):
    for j in range(i + 1, 16):
        if all_true[i] == all_true[j]:
            continue
        pairs += 1
        if np.sign(all_true[i] - all_true[j]) != np.sign(all_imp[i] - all_imp[j]):
            inv += 1
print(f"跨 prompt 输出对的排序不一致率 = {inv}/{pairs} = {inv / pairs:.4f}")

# 图 4：两个 prompt 的真实奖励 vs 隐式奖励
fig, ax = plt.subplots(figsize=(8.6, 5.0))
x = np.arange(K)
width = 0.38
ax.bar(x - width / 2, r1, width, label="prompt 1：真实奖励", color=BLUE, alpha=0.9)
ax.bar(x + width / 2, s1["r_imp"], width, label="prompt 1：隐式奖励", color=BLUE, alpha=0.35,
       hatch="//", edgecolor=BLUE)
ax.plot(x, r2, color=ORANGE, lw=2, marker="o", ms=4, label="prompt 2：真实奖励（全 1.0）")
ax.axhline(s2["r_imp"][0], color=RED, ls="--", lw=1.5,
           label=f"prompt 2：隐式奖励（全 {s2['r_imp'][0]:.2f}）")
ax.set_xlabel("候选输出编号")
ax.set_ylabel("奖励值")
ax.set_title("同一套 r，跨 prompt 后隐式奖励被各自的 Z(x) 平移")
ax.legend(fontsize=8.5, loc="upper right")
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(CHARTS / "chart-04-partition-cancellation.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-04-partition-cancellation.png'}")

print("\n[summary]", json.dumps({
    "recover_max_abs_err_p1": float(np.max(np.abs(s1["r_hat"] - r1))),
    "recover_max_abs_err_p2": float(np.max(np.abs(s2["r_hat"] - r2))),
    "same_prompt_pair_max_diff": float(max_diff),
    "Z_implicit_p1": s1["Z_imp"],
    "Z_implicit_p2": s2["Z_imp"],
    "beta_logZ_p1": beta * s1["logZ"],
    "beta_logZ_p2": beta * s2["logZ"],
    "cross_prompt_inconsistency": inv / pairs,
}, ensure_ascii=False))
