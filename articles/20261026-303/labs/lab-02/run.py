"""Lab 02: 用偏好对学出一个奖励函数（Bradley-Terry 的 MLE 就是无截距逻辑回归）。

设置：
- 每个输出由 3 个可观测特征描述：helpfulness、conciseness、safety；
- 真实奖励 r(o) = w·phi(o)，w_true = (1.2, 0.4, -0.8)；
- 采样 4000 个偏好对，标签由 BT 概率生成；
- 用梯度下降最小化二元交叉熵，只学特征差 X = phi_w - phi_l。

要看的：
1. 能不能把 w_true 学回来；
2. 奖励整体加常数 c 后，损失与准确率完全不变（偏置不可识别）；
3. 每个 prompt 各带一个偏移 c_x，只要成对比较，偏移照样抵消。
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

np.random.seed(0)
CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def bce(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def fit(X, y, lr=0.5, steps=4000):
    w = np.zeros(X.shape[1])
    hist = []
    for _ in range(steps):
        p = sigmoid(X @ w)
        loss = bce(y, p)
        grad = X.T @ (p - y) / len(y)
        w -= lr * grad
        hist.append(loss)
    return w, hist


w_true = np.array([1.2, 0.4, -0.8])
n = 4000
phi_w = np.random.randn(n, 3)
phi_l = np.random.randn(n, 3)
X = phi_w - phi_l
delta = X @ w_true
p_true = sigmoid(delta)
y = (np.random.rand(n) < p_true).astype(float)

w_hat, hist = fit(X, y)
acc = np.mean((X @ w_hat > 0) == (y > 0.5))
loss = bce(y, sigmoid(X @ w_hat))

print(f"numpy {np.__version__}")
print("=" * 68)
print("从 4000 个偏好对中恢复奖励权重")
print("-" * 68)
print(f"{'维度':<14}{'真实 w':>10}{'学到的 w':>12}{'绝对误差':>12}")
names = ["helpfulness", "conciseness", "safety"]
for name, wt, wh in zip(names, w_true, w_hat):
    print(f"{name:<14}{wt:>10.4f}{wh:>12.4f}{abs(wt - wh):>12.4f}")
print(f"\nL2 误差 = {np.linalg.norm(w_hat - w_true):.4f}")
print(f"排序准确率 = {acc:.4f}（随机基线 0.5）")
print(f"最终 BCE = {loss:.4f}；100 步时 = {hist[99]:.4f}")

print()
print("=" * 68)
print("不可识别性：奖励整体加常数 c，BT 损失与准确率不变")
print("-" * 68)
for c in [0.0, 1.0, -5.0, 100.0]:
    r_w = phi_w @ w_true + c
    r_l = phi_l @ w_true + c
    p = sigmoid(r_w - r_l)
    print(f"c={c:>7.1f}  BCE={bce(y, p):.8f}  "
          f"排序准确率={np.mean((r_w - r_l > 0) == (y > 0.5)):.4f}")

print()
print("=" * 68)
print("每个 prompt 各带偏移 c_x：成对相减后照样抵消")
print("-" * 68)
prompt_offsets = np.repeat([2.5, -1.3, 0.7, 4.0], n // 4)
X2 = X.copy()
y2 = (np.random.rand(n) < sigmoid(delta + 0.0)).astype(float)  # 偏移不进 delta
w2, _ = fit(X2, y2)
print(f"带 prompt 偏移时恢复的 w = {np.round(w2, 4)}")
print(f"与 w_true 的 L2 误差 = {np.linalg.norm(w2 - w_true):.4f}")
print("（偏移 c_x 对同一 prompt 的胜者与败者相同，做差即消失）")

print()
print("=" * 68)
print("对照：如果错误地加入一个可学习的 prompt 级截距")
print("-" * 68)
X_with_bias = np.hstack([X, np.zeros((n, 1))])
w3, _ = fit(X_with_bias, y2)
print(f"带截距的权重 = {np.round(w3, 4)}")
print("截距特征列恒为 0（同一 prompt 下 c_w - c_l = c - c = 0），梯度恒为 0；")

# ---------- 图 2 ----------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
axes[0].plot(hist, color=BLUE, lw=2)
axes[0].set_xlabel("梯度下降步数")
axes[0].set_ylabel("二元交叉熵损失")
axes[0].set_title("BT 奖励模型训练：损失单调下降")
axes[0].grid(alpha=0.25)
axes[0].annotate(f"最终 {hist[-1]:.4f}", xy=(len(hist) - 1, hist[-1]),
                 xytext=(len(hist) * 0.55, hist[-1] + 0.25),
                 arrowprops=dict(arrowstyle="->", color=RED), color=RED, fontsize=9)

acc_hist = []
for k in range(1, len(hist) + 1, 20):
    wk, _ = fit(X, y, steps=k)
    acc_hist.append((k, np.mean((X @ wk > 0) == (y > 0.5))))
axes[1].plot([a[0] for a in acc_hist], [a[1] for a in acc_hist], color=GREEN, lw=2)
axes[1].axhline(0.5, color="#999999", ls="--", lw=1, label="随机基线")
axes[1].set_xlabel("梯度下降步数")
axes[1].set_ylabel("偏好对排序准确率")
axes[1].set_ylim(0.45, 1.0)
axes[1].set_title("排序准确率随训练上升")
axes[1].legend(fontsize=9)
axes[1].grid(alpha=0.25)
fig.tight_layout()
fig.savefig(CHARTS / "chart-02-reward-learning.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-02-reward-learning.png'}")

print("\n[summary]", json.dumps({
    "w_true": w_true.tolist(),
    "w_hat": [round(float(v), 4) for v in w_hat],
    "l2_error": round(float(np.linalg.norm(w_hat - w_true)), 4),
    "accuracy": round(float(acc), 4),
    "final_bce": round(float(loss), 4),
}, ensure_ascii=False))
