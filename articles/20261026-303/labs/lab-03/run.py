"""Lab 03: KL 约束奖励最大化的闭式解与数值优化对拍。

目标：max_pi  E_pi[r] - beta * KL(pi || pi_ref)
闭式解：pi*(y) = pi_ref(y) exp(r(y)/beta) / Z，Z = sum_y pi_ref(y) exp(r(y)/beta)

做法：
1. 在 8 个候选输出的有限空间里，对每个 beta 用闭式解直接算 pi*；
2. 用 scipy 在单纯形（softmax 参数化）上做数值优化，比较两者的最大绝对差；
3. 画出 E[r] 对 KL 的 Pareto 前沿，展示 beta 如何充当“温度”；
4. 踩坑：beta 很小时直接算 exp(r/beta) 会溢出，必须用 log-sum-exp。
"""
import json
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp

np.random.seed(1)
CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def softmax(z):
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


K = 8
r = np.array([0.2, 1.0, -0.5, 1.5, 0.0, 0.8, -1.2, 0.4])
base_logits = np.array([0.5, -0.2, 0.1, 0.0, 0.8, -0.4, 0.3, -0.9])
pi_ref = softmax(base_logits)

print(f"numpy {np.__version__}")
print("=" * 76)
print("8 个候选输出的奖励 r：", np.round(r, 2))
print("参考策略 pi_ref：", np.round(pi_ref, 4))
print("=" * 76)
print(f"{'beta':>6} {'E_pi[r]':>9} {'KL':>9} {'目标值J':>10} {'闭式 vs 数值':>14} {'sum(pi*)':>10}")
print("-" * 76)

rows = []
for beta in [0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0]:
    log_pi_star = np.log(pi_ref) + r / beta
    logZ = logsumexp(log_pi_star)
    pi_star = np.exp(log_pi_star - logZ)
    Er = float(pi_star @ r)
    KL = float(np.sum(pi_star * (np.log(pi_star) - np.log(pi_ref))))
    J = Er - beta * KL

    def neg_obj(theta):
        pi = softmax(theta)
        return -(float(pi @ r) - beta * float(np.sum(pi * (np.log(pi) - np.log(pi_ref)))))

    res = minimize(neg_obj, np.zeros(K), method="BFGS", options={"gtol": 1e-10})
    pi_num = softmax(res.x)
    gap = float(np.max(np.abs(pi_star - pi_num)))
    rows.append({"beta": beta, "Er": Er, "KL": KL, "J": J, "gap": gap})
    print(f"{beta:>6.1f} {Er:>9.4f} {KL:>9.4f} {J:>10.4f} {gap:>14.2e} {pi_star.sum():>10.6f}")

print()
print("=" * 76)
print("闭式解验证：pi* 是否正比于 pi_ref * exp(r/beta)（取比值应恒定）")
print("-" * 76)
beta = 0.5
pi_star = softmax(np.log(pi_ref) + r / beta)
ratios = pi_star / (pi_ref * np.exp(r / beta))
print("pi* / (pi_ref * exp(r/beta)) =", np.round(ratios, 10))
print(f"最大值 - 最小值 = {ratios.max() - ratios.min():.2e}（应为 0，常数即 1/Z）")

print()
print("=" * 76)
print("踩坑：beta 极小时直接 exp(r/beta) 溢出；log-sum-exp 稳定")
print("-" * 76)
small_beta = 0.001
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    naive = np.exp(r / small_beta)
    print(f"beta={small_beta}: exp(r/beta) 最大值 = {naive.max():.3e}，"
          f"是否溢出 = {np.isinf(naive).any()}，警告数 = {len(caught)}")
logZ_stable = logsumexp(np.log(pi_ref) + r / small_beta)
print(f"log-sum-exp 稳定计算：logZ = {logZ_stable:.6f}（Z 本身超出 float64 范围，但 pi* 只需 logZ）")
pi_star_small = np.exp(np.log(pi_ref) + r / small_beta - logZ_stable)
print(f"beta={small_beta} 时 pi* = {np.round(pi_star_small, 6)}")
print("结论：beta 越小越接近 argmax（这里唯一最大值在索引 3），但直接算 Z 会先炸。")

# ---------- 图 3：Pareto 前沿 ----------
betas = np.logspace(-2, 2, 60)
front = []
for b in betas:
    logp = np.log(pi_ref) + r / b
    p = np.exp(logp - logsumexp(logp))
    front.append((float(np.sum(p * (np.log(p) - np.log(pi_ref)))),
                  float(p @ r), b))
front = np.array(front)

fig, ax = plt.subplots(figsize=(8.2, 5.0))
sc = ax.scatter(front[:, 0], front[:, 1], c=np.log10(front[:, 2]),
                cmap="viridis", s=32, zorder=4)
ax.plot(front[:, 0], front[:, 1], color="#888888", lw=1, alpha=0.7, zorder=2)
for b in [0.1, 0.5, 1.0, 5.0]:
    idx = int(np.argmin(np.abs(front[:, 2] - b)))
    ax.annotate(f"β={b:g}", (front[idx, 0], front[idx, 1]),
                textcoords="offset points", xytext=(7, 6), fontsize=9)
ax.axhline(r.max(), color=RED, ls="--", lw=1.2, label=f"reward 上界 max r = {r.max():.1f}")
ax.set_xlabel("KL(π* ‖ π_ref)")
ax.set_ylabel("期望奖励 E_π*[r]")
ax.set_title("β 是旋钮：从贴近参考模型（左）到追求奖励（右）")
ax.legend(fontsize=9)
ax.grid(alpha=0.25)
cb = fig.colorbar(sc, ax=ax)
cb.set_label("log10(β)")
fig.tight_layout()
fig.savefig(CHARTS / "chart-03-kl-pareto.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-03-kl-pareto.png'}")

print("\n[summary]", json.dumps({
    "beta_grid": [row["beta"] for row in rows],
    "max_closed_form_vs_numeric_gap": max(row["gap"] for row in rows),
    "J_at_beta_0.5": [row["J"] for row in rows if row["beta"] == 0.5][0],
}, ensure_ascii=False))
