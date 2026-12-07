"""Lab 09: 50 行从零实现 DPO（4 个候选、单一 prompt）。

这不是 LLM，是一个 4 类 softmax 策略；但 DPO 的所有零件都在：
- reference 策略 theta_ref
- 当前策略 theta
- winner / loser
- beta * (log-ratio 差) 的 BCE
- 训练后隐式奖励的配分函数 = 1
"""
import json
import numpy as np
from scipy.special import logsumexp

np.random.seed(3)
BETA = 0.5
LR = 2.0
STEPS = 200
WIN, LOSE = 0, 2

theta_ref = np.array([0.2, -0.1, 0.0, 0.3])
theta = theta_ref.copy()

def logp(t):
    return t - logsumexp(t)

def dpo_loss(t):
    lr = logp(t) - logp(theta_ref)
    margin = BETA * (lr[WIN] - lr[LOSE])
    return -np.log(1.0 / (1.0 + np.exp(-margin))), margin

def dpo_grad(t):
    _, margin = dpo_loss(t)
    g = np.zeros_like(t)
    g[WIN], g[LOSE] = 1.0, -1.0
    return -(1.0 - 1.0 / (1.0 + np.exp(-margin))) * BETA * g

print(f"numpy {np.__version__} | beta={BETA} lr={LR} steps={STEPS}")
print(f"theta_ref = {theta_ref.tolist()}")
print(f"winner = #{WIN}, loser = #{LOSE}")
print("=" * 68)
print(f"{'step':>5} {'loss':>10} {'margin':>10} {'pi(w)':>9} {'pi(l)':>9}")
traj = []
for step in range(STEPS + 1):
    loss, margin = dpo_loss(theta)
    pi = np.exp(logp(theta))
    traj.append((step, loss, margin, pi[WIN], pi[LOSE]))
    if step % 40 == 0:
        print(f"{step:>5} {loss:>10.6f} {margin:>10.4f} {pi[WIN]:>9.6f} {pi[LOSE]:>9.6f}")
    theta = theta - LR * dpo_grad(theta)

pi_final = np.exp(logp(theta))
lr_final = logp(theta) - logp(theta_ref)
r_implicit = BETA * lr_final
Z_implicit = float(np.sum(np.exp(logp(theta_ref)) * np.exp(r_implicit / BETA)))
p_win = 1.0 / (1.0 + np.exp(-(r_implicit[WIN] - r_implicit[LOSE])))

print()
print("=" * 68)
print("训练后")
print("-" * 68)
print(f"theta        = {np.round(theta, 5).tolist()}")
print(f"pi_final     = {np.round(pi_final, 6).tolist()}")
print(f"r_implicit   = {np.round(r_implicit, 6).tolist()}")
print(f"Z_implicit   = {Z_implicit:.12f}   （应为 1）")
print(f"P(winner>loser) = {p_win:.6f}   （训练前 {1/(1+np.exp(-(theta_ref[WIN]-theta_ref[LOSE]))):.6f}）")
print(f"pi_ref 的配分函数 Z_ref = {np.sum(np.exp(logp(theta_ref))):.12f}")

print("\n[summary]", json.dumps({
    "final_loss": round(traj[-1][1], 6),
    "final_margin": round(traj[-1][2], 6),
    "pi_winner": round(float(pi_final[WIN]), 6),
    "pi_loser": round(float(pi_final[LOSE]), 6),
    "Z_implicit": round(Z_implicit, 12),
    "p_win": round(float(p_win), 6),
}, ensure_ascii=False))
