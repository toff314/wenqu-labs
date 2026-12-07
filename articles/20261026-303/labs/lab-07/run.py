"""Lab 07: SFT 的 loss mask 与 LoRA 的参数账本。

三件事：
1. 同一段 "prompt + response"，全序列 CE 和 response-only CE 差多少；
   response-only 时 prompt token 的梯度必须为 0。
2. LoRA 的参数占比：原矩阵 k*d，LoRA 只训练 r*(k+d)。
3. LoRA 的前向/合并等价性：h = xW + (alpha/r) xAB == x(W + (alpha/r)AB)。
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

np.random.seed(11)
CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def log_softmax(z):
    z = z - z.max(axis=-1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=-1, keepdims=True))


# ---------- 1. SFT loss mask ----------
# 4 个位置：prompt 占前 2 个，response 占后 2 个；词表 6。
V = 6
logits = np.array([
    [2.0, 0.1, -0.3, 0.0, 0.2, -0.5],
    [0.1, 1.8, 0.2, -0.4, 0.0, 0.1],
    [0.0, 0.2, 2.2, 0.1, -0.2, 0.0],
    [0.3, -0.1, 0.0, 1.9, 0.2, 0.1],
])
targets = np.array([4, 1, 2, 3])          # prompt 的两个目标 + response 的两个目标
mask = np.array([0.0, 0.0, 1.0, 1.0])     # 只在 response 上算 loss

logp = log_softmax(logits)
token_loss = -logp[np.arange(4), targets]
full_loss = token_loss.mean()
resp_loss = (token_loss * mask).sum() / mask.sum()

print(f"numpy {np.__version__}")
print("=" * 72)
print("1) SFT：全序列 CE vs response-only CE")
print("-" * 72)
print(f"{'pos':>4} {'target':>7} {'logp':>9} {'loss':>9} {'mask':>5}")
for i in range(4):
    print(f"{i:>4} {targets[i]:>7} {logp[i, targets[i]]:>9.5f} {token_loss[i]:>9.5f} {mask[i]:>5.0f}")
print(f"\n全序列平均 CE        = {full_loss:.6f}")
print(f"response-only 平均 CE = {resp_loss:.6f}")
print("prompt token 被 mask 后，对参数的梯度贡献为 0（乘 0 即 0）。")
print("注意：分母用 mask.sum() 而不是序列长度，否则长 prompt 会把 loss 稀释。")

# ---------- 2. LoRA 参数账本 ----------
d = k = 4096
ranks = [1, 2, 4, 8, 16, 32, 64]
orig = d * k
rows = []
print()
print("=" * 72)
print("2) LoRA 参数账本：d = k = 4096")
print("-" * 72)
print(f"{'rank':>5} {'LoRA params':>13} {'original':>12} {'占比':>9} {'压缩倍数':>10}")
for r in ranks:
    lora = r * (d + k)
    rows.append((r, lora, lora / orig))
    print(f"{r:>5} {lora:>13,} {orig:>12,} {lora/orig:>8.3%} {orig/lora:>10.0f}x")
print("公式：原矩阵 k*d；LoRA 只训练 A[k,r] 与 B[r,d]，共 r(k+d)。")
print("r=8 时占比不到 0.4%，但 r 不是越大越好：秩越高，越接近全参数微调，也越容易过拟合。")

# ---------- 3. 前向 / 合并等价性 ----------
d2 = 256
r2 = 8
alpha = 16.0
scale = alpha / r2
x = np.random.randn(3, d2).astype(np.float64)
W = np.random.randn(d2, d2).astype(np.float64) * 0.02
A = np.random.randn(d2, r2).astype(np.float64) * 0.01
B = np.random.randn(r2, d2).astype(np.float64) * 0.01

h_unmerged = x @ W + scale * (x @ A @ B)
h_merged = x @ (W + scale * (A @ B))
max_diff = float(np.max(np.abs(h_unmerged - h_merged)))

print()
print("=" * 72)
print("3) LoRA 前向 vs 合并权重（d=256, r=8, alpha=16 -> scale=2）")
print("-" * 72)
print(f"max|h_unmerged - h_merged| = {max_diff:.3e}")
print(f"W 的参数量       = {d2*d2:,}")
print(f"LoRA 的参数量    = {r2*(d2+d2):,}")
print(f"合并后推理仍是 1 个矩阵，额外延迟为 0（因为 AB 已经加进 W）。")
print("踩坑：alpha/r 的缩放别丢；很多实现默认 alpha=r，于是 scale=1，看起来也对，")
print("      但换 alpha 时不同 rank 的实验就不可比了。")

# ---------- 图 7 ----------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
rr = np.array([r for r, _, _ in rows])
pct = np.array([p * 100 for _, _, p in rows])
axes[0].plot(rr, pct, marker="o", color=BLUE, lw=2)
axes[0].set_xscale("log", base=2)
axes[0].set_yscale("log")
axes[0].set_xlabel("LoRA rank r")
axes[0].set_ylabel("可训练参数占比 (%)")
axes[0].set_title("d=k=4096：rank=8 只训练 0.39% 参数")
axes[0].grid(alpha=0.25, which="both")

axes[1].bar(["full CE", "response-only"], [full_loss, resp_loss], color=[RED, GREEN], width=0.5)
axes[1].set_ylabel("交叉熵")
axes[1].set_title("SFT 只应在 response 上算 loss")
for i, v in enumerate([full_loss, resp_loss]):
    axes[1].text(i, v + 0.02, f"{v:.4f}", ha="center", fontsize=9)
axes[1].set_ylim(0, max(full_loss, resp_loss) * 1.3)
axes[1].grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(CHARTS / "chart-07-lora-sft.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-07-lora-sft.png'}")

print("\n[summary]", json.dumps({
    "full_ce": float(full_loss),
    "response_only_ce": float(resp_loss),
    "lora_ratio_rank8": float(rows[3][2]),
    "merge_max_abs_diff": max_diff,
}, ensure_ascii=False))
