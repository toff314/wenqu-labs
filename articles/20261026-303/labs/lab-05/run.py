"""Lab 05: DPO 损失的梯度——解析式、有限差分对拍、训练轨迹。

L_DPO = -log sigmoid( beta * [ (log pi_theta(y_w) - log pi_ref(y_w))
                              - (log pi_theta(y_l) - log pi_ref(y_l)) ] )

关键推导：margin m 对 theta 的梯度是 beta*(e_w - e_l)，softmax 项完全抵消。
因此 dL/dtheta = -(1 - sigmoid(m)) * beta * (e_w - e_l)。
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.special import logsumexp

np.random.seed(3)
CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def softmax(z):
    return np.exp(z - logsumexp(z))


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def logp(theta):
    return theta - logsumexp(theta)


K = 4
w, l = 0, 2
theta_ref = np.array([0.2, -0.1, 0.0, 0.3])
pi_ref = softmax(theta_ref)


def dpo_loss(theta, beta):
    lr = logp(theta) - logp(theta_ref)
    m = beta * (lr[w] - lr[l])
    return -np.log(sigmoid(m)), m


def dpo_grad(theta, beta):
    _, m = dpo_loss(theta, beta)
    g = np.zeros(K)
    g[w] = 1.0
    g[l] = -1.0
    return -(1.0 - sigmoid(m)) * beta * g


print(f"numpy {np.__version__}")
print("=" * 72)
print("1) 解析梯度 vs 有限差分（theta 在参考点附近随机扰动）")
print("-" * 72)
beta = 0.5
theta0 = theta_ref + np.array([0.07, -0.03, 0.05, 0.02])
g_ana = dpo_grad(theta0, beta)
eps = 1e-6
g_num = np.zeros(K)
for k in range(K):
    e = np.zeros(K)
    e[k] = eps
    g_num[k] = (dpo_loss(theta0 + e, beta)[0] - dpo_loss(theta0 - e, beta)[0]) / (2 * eps)
print("解析梯度 =", np.round(g_ana, 8))
print("数值梯度 =", np.round(g_num, 8))
print(f"最大绝对误差 = {np.max(np.abs(g_ana - g_num)):.2e}")
print(f"最大相对误差 = {np.max(np.abs(g_ana - g_num) / (np.abs(g_num) + 1e-12)):.2e}")

print()
print("=" * 72)
print("2) 梯度方向：只动 winner 和 loser，其余 logit 梯度为 0")
print("-" * 72)
for k in range(K):
    tag = " <- winner" if k == w else (" <- loser" if k == l else "")
    print(f"theta[{k}] 梯度 = {g_ana[k]:+.8f}{tag}")

print()
print("=" * 72)
print("3) 训练轨迹（beta=0.5, lr=2.0, 30 步）")
print("-" * 72)
beta, lr_step, steps = 0.5, 2.0, 30
theta = theta_ref.copy()
print(f"{'step':>4} {'loss':>10} {'margin':>10} {'pi(w)':>9} {'pi(l)':>9} {'lr_w':>9} {'lr_l':>9}")
traj = []
for t in range(steps + 1):
    loss, m = dpo_loss(theta, beta)
    pi = softmax(theta)
    lrs = logp(theta) - logp(theta_ref)
    traj.append((t, loss, m, pi[w], pi[l], lrs[w], lrs[l]))
    if t % 6 == 0:
        print(f"{t:>4} {loss:>10.5f} {m:>10.5f} {pi[w]:>9.5f} {pi[l]:>9.5f} "
              f"{lrs[w]:>9.5f} {lrs[l]:>9.5f}")
    theta = theta - lr_step * dpo_grad(theta, beta)

print()
print("=" * 72)
print("4) beta 的作用：同样 30 步，beta 越大 margin 推得越快（也越容易饱和）")
print("-" * 72)
print(f"{'beta':>6} {'final loss':>12} {'final margin':>14} {'final pi(w)':>13}")
beta_rows = []
for b in [0.05, 0.1, 0.5, 1.0, 2.0]:
    th = theta_ref.copy()
    for _ in range(steps):
        th = th - lr_step * dpo_grad(th, b)
    loss, m = dpo_loss(th, b)
    beta_rows.append((b, loss, m, float(softmax(th)[w])))
    print(f"{b:>6.2f} {loss:>12.6f} {m:>14.6f} {softmax(th)[w]:>13.6f}")

print()
print("=" * 72)
print("5) 与 BT 奖励损失的关系")
print("-" * 72)
theta_test = theta_ref + np.array([0.1, 0.0, -0.1, 0.0])
loss_dpo, m = dpo_loss(theta_test, beta)
loss_bt = np.logaddexp(0.0, -m)   # -log sigmoid(m) = softplus(-m)
print(f"L_DPO = {loss_dpo:.10f}")
print(f"L_BT  = log(1+exp(-m)) = {loss_bt:.10f}")
print(f"差异 = {abs(loss_dpo - loss_bt):.2e}")
print("即：DPO 就是把隐式奖励差 beta*log(pi/pi_ref) 塞进 Bradley-Terry 的 BCE。")

# ---------- 图 5 ----------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
for b, color in [(0.1, GREEN), (0.5, BLUE), (1.0, ORANGE)]:
    th = theta_ref.copy()
    curve = []
    for _ in range(60):
        curve.append(dpo_loss(th, b)[0])
        th = th - lr_step * dpo_grad(th, b)
    axes[0].plot(curve, color=color, lw=2, label=f"β={b}")
axes[0].set_xlabel("梯度下降步数")
axes[0].set_ylabel("DPO 损失")
axes[0].set_title("DPO 损失下降（lr=2.0）")
axes[0].legend(fontsize=9)
axes[0].grid(alpha=0.25)

axes[1].plot([r[0] for r in traj], [r[3] for r in traj], color=GREEN, lw=2, label="π_θ(winner)")
axes[1].plot([r[0] for r in traj], [r[4] for r in traj], color=RED, lw=2, label="π_θ(loser)")
axes[1].plot([r[0] for r in traj], [r[1] for r in traj], color=BLUE, lw=1.6, ls="--", label="loss")
axes[1].set_xlabel("梯度下降步数")
axes[1].set_ylabel("概率 / 损失")
axes[1].set_title("赢家概率升、输家概率降（β=0.5）")
axes[1].legend(fontsize=9)
axes[1].grid(alpha=0.25)
fig.tight_layout()
fig.savefig(CHARTS / "chart-05-dpo-gradient.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-05-dpo-gradient.png'}")

print("\n[summary]", json.dumps({
    "grad_max_abs_err": float(np.max(np.abs(g_ana - g_num))),
    "final_loss_beta_0.5": traj[-1][1],
    "final_margin_beta_0.5": traj[-1][2],
    "final_pi_winner_beta_0.5": traj[-1][3],
    "final_pi_loser_beta_0.5": traj[-1][4],
    "bt_equivalence_abs_diff": float(abs(loss_dpo - loss_bt)),
}, ensure_ascii=False))
