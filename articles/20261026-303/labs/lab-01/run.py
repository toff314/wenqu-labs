"""Lab 01: Bradley-Terry 模型的四条可验证性质。

验证：
1. P(i ≻ j) = sigma(z_i - z_j) 与 logit 定义互为逆运算；
2. 互补性 P(i≻j) + P(j≻i) = 1；
3. 整体平移不变性：z_i, z_j 同时加 c，偏好概率不变；
4. 蒙特卡洛校准：按 BT 概率采样 20 万次，经验频率收敛到理论值。
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

np.random.seed(42)
CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False

BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


print(f"numpy {np.__version__}")
print("=" * 68)
print("性质 1：logit(P) == z_i - z_j，odds == exp(z_i - z_j)")
print("-" * 68)
print(f"{'z_i':>6} {'z_j':>6} {'delta':>7} {'P(i>j)':>9} {'logit(P)':>10} {'exp(delta)':>11}")
for zi, zj in [(1.0, 0.0), (0.5, 0.5), (2.0, -1.0), (0.0, 3.0), (-2.0, -2.0)]:
    delta = zi - zj
    p = sigmoid(delta)
    print(f"{zi:>6.1f} {zj:>6.1f} {delta:>7.1f} {p:>9.6f} "
          f"{np.log(p / (1 - p)):>10.6f} {np.exp(delta):>11.6f}")

print()
print("性质 2：互补性 P(i>j) + P(j>i) = 1")
print("-" * 68)
for zi, zj in [(1.0, 0.0), (0.4, -1.3)]:
    p_ij = sigmoid(zi - zj)
    p_ji = sigmoid(zj - zi)
    print(f"z=({zi:+.1f},{zj:+.1f})  P(i>j)={p_ij:.8f}  P(j>i)={p_ji:.8f}  sum={p_ij + p_ji:.8f}")

print()
print("性质 3：整体平移不变性（这也是 DPO 里 Z(x) 能消失的根）")
print("-" * 68)
zi, zj = 1.2, -0.7
base_p = sigmoid(zi - zj)
for c in [0.0, 5.0, -3.7, 100.0]:
    p = sigmoid((zi + c) - (zj + c))
    print(f"c={c:>7.1f}  P(i>j)={p:.12f}  与 c=0 的差={abs(p - base_p):.3e}")

print()
print("对照：放大分数会改变概率（BT 只对平移不变，不对缩放不变）")
print("-" * 68)
for scale in [1.0, 2.0, 0.5]:
    p = sigmoid(scale * (zi - zj))
    print(f"scale={scale:>4.1f}  P(i>j)={p:.8f}")

print()
print("性质 4：蒙特卡洛校准（每条 delta 采样 200000 对）")
print("-" * 68)
N = 200_000
calib = []
for delta in [-2.0, -1.0, -0.5, 0.0, 0.5, 1.0, 2.0]:
    draws = np.random.rand(N) < sigmoid(delta)
    emp = draws.mean()
    se = np.sqrt(sigmoid(delta) * (1 - sigmoid(delta)) / N)
    calib.append((delta, sigmoid(delta), emp, se))
    print(f"delta={delta:>+4.1f}  理论={sigmoid(delta):.5f}  经验={emp:.5f}  "
          f"标准误={se:.5f}  偏差={emp - sigmoid(delta):+.5f}")

print()
print("补充：delta 极大 / 极小时的数值行为")
print("-" * 68)
for delta in [-50.0, -20.0, 20.0, 50.0]:
    p = sigmoid(delta)
    print(f"delta={delta:>+5.1f}  P={p:.3e}  logit(P)={np.log(p / (1 - p)) if 0 < p < 1 else 'NaN/inf'}")

# ---------- 图 1 ----------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
d = np.linspace(-6, 6, 400)
axes[0].plot(d, sigmoid(d), color=BLUE, lw=2.2, label=r"$P=\sigma(\Delta)$")
axes[0].axhline(0.5, color="#999999", ls="--", lw=1)
axes[0].axvline(0, color="#999999", ls="--", lw=1)
axes[0].scatter([row[0] for row in calib], [row[2] for row in calib],
                color=RED, zorder=5, s=42, label="蒙特卡洛（20 万次/点）")
axes[0].set_xlabel("分数差 Δ = z_i − z_j")
axes[0].set_ylabel("P(i 胜 j)")
axes[0].set_title("Bradley–Terry：分数差经 sigmoid 变成胜率")
axes[0].legend(loc="lower right", fontsize=9)
axes[0].grid(alpha=0.25)

cvals = [-10, -2, 0, 2, 10]
pvals = [sigmoid(zi - zj) for _ in cvals]
axes[1].bar([f"c={c}" for c in cvals], pvals, color=GREEN, width=0.55)
axes[1].set_ylim(0.0, 1.0)
axes[1].set_ylabel("P(i 胜 j)")
axes[1].set_title("同时给两个分数加 c：概率不动")
for i, v in enumerate(pvals):
    axes[1].text(i, v + 0.02, f"{v:.6f}", ha="center", fontsize=8)
axes[1].grid(axis="y", alpha=0.25)

fig.tight_layout()
fig.savefig(CHARTS / "chart-01-bt-sigmoid.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-01-bt-sigmoid.png'}")

summary = {
    "logit_identity_max_abs_err": float(max(
        abs(np.log(sigmoid(dl) / (1 - sigmoid(dl))) - dl) for dl in [-2, -0.5, 0, 0.5, 2]
    )),
    "complement_max_abs_err": float(abs(sigmoid(1 - 0) + sigmoid(0 - 1) - 1)),
    "shift_max_abs_err": float(max(abs(sigmoid((zi + c) - (zj + c)) - base_p)
                                  for c in [0.0, 5.0, -3.7, 100.0])),
    "calibration_max_abs_dev": float(max(abs(row[2] - row[1]) for row in calib)),
}
print("\n[summary]", json.dumps(summary, ensure_ascii=False))
