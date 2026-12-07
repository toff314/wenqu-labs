"""Lab 06: DPO 隐式奖励的长度偏置（数学事实，不是实测结论）。

DPO 的隐式奖励是序列级对数概率比之和：
    r_imp(y) = beta * sum_t log( pi_theta(y_t|...) / pi_ref(y_t|...) )
若每个 token 的平均对数比相同，序列越长，r_imp 的绝对值越大，偏好 margin 也越大。
这就是 R-DPO / SimPO 做长度归一化的动机。

本 lab 用受控构造展示这一算术事实，并对比 SimPO 式长度归一化后的 margin。
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def softplus(x):
    return np.logaddexp(0.0, x)


beta = 0.1
ell_w = 0.10   # winner 每 token 的平均对数概率比
ell_l = 0.00   # loser 每 token 的平均对数概率比

print(f"numpy {np.__version__} | beta={beta}, 每 token 平均 log-ratio: "
      f"winner={ell_w}, loser={ell_l}")
print("=" * 86)
print("两种等质量回答，只是长度不同：隐式奖励 margin 随长度线性增长")
print("-" * 86)
print(f"{'winner 长度':>12} {'loser 长度':>10} {'r_imp(w)':>10} {'r_imp(l)':>10} "
      f"{'margin':>9} {'DPO loss':>10} {'SimPO margin':>13}")
rows = []
for Lw, Ll in [(5, 5), (10, 5), (20, 5), (50, 5), (20, 20), (50, 50)]:
    rw = beta * ell_w * Lw
    rl = beta * ell_l * Ll
    m = rw - rl
    loss = softplus(-m)
    m_simpo = beta * (ell_w - ell_l)          # 长度归一化后与长度无关
    rows.append((Lw, Ll, rw, rl, m, loss, m_simpo))
    print(f"{Lw:>12} {Ll:>10} {rw:>10.4f} {rl:>10.4f} {m:>9.4f} "
          f"{loss:>10.5f} {m_simpo:>13.4f}")

print()
print("对照 1：两种回答每 token 质量相同但一长一短，长的那一方 margin 被放大")
print(f"  Lw=5 时 margin = {rows[0][4]:.4f}")
print(f"  Lw=50 时 margin = {rows[3][4]:.4f}  （是 5 token 的 {rows[3][4] / rows[0][4]:.0f} 倍）")
print("注意：每 token 的质量完全一样，差别只来自加法次数。")

print()
print("对照 2：为什么长度归一化能消掉它")
print("  DPO:  r_imp = beta * sum_t logratio_t          -> 随长度增长")
print("  SimPO: r_imp = (beta/|y|) * sum_t logratio_t   -> 等于每 token 平均值，与长度无关")
print(f"  SimPO margin 在所有长度组合下恒为 {rows[0][6]:.4f}")

# 图 6
fig, ax = plt.subplots(figsize=(8.4, 4.8))
lengths = [5, 10, 20, 50]
margins = [beta * ell_w * L for L in lengths]
losses = [softplus(-m) for m in margins]
x = np.arange(len(lengths))
ax.bar(x - 0.2, margins, 0.4, color=BLUE, label="DPO margin（未归一化）")
ax.bar(x + 0.2, losses, 0.4, color=ORANGE, label="DPO loss")
ax.axhline(rows[0][6], color=GREEN, ls="--", lw=1.8, label="SimPO 长度归一化 margin")
ax.set_xticks(x)
ax.set_xticklabels([f"{L} token" for L in lengths])
ax.set_ylabel("数值")
ax.set_title("每 token 质量相同，DPO margin 却随长度线性增长")
ax.legend(fontsize=9)
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(CHARTS / "chart-06-length-bias.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-06-length-bias.png'}")

print("\n[summary]", json.dumps({
    "beta": beta,
    "margin_at_len_5": rows[0][4],
    "margin_at_len_50": rows[3][4],
    "ratio_50_over_5": rows[3][4] / rows[0][4],
    "simpo_margin": rows[0][6],
}, ensure_ascii=False))
