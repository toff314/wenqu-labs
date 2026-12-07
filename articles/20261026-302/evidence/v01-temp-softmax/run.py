import numpy as np
from scipy.optimize import minimize

WORDS = ["all", "the", "your", "that"]

def softmax(x):
    x = x - x.max()
    e = np.exp(x)
    return e / e.sum()

def top_prob(logits, tau):
    return softmax(logits / tau)[0]

# 复现 SLP3 第7章图7.21的三组标定点:
# τ=1 时最优候选 p=0.44 ; τ=0.5 时 p=0.59 ; τ=0.1 时 p=0.95
def loss(u):
    u = np.array([u[0], u[1], u[2], 0.0])  # 固定最后一个 logit 为 0
    return (top_prob(u, 1.0) - 0.44) ** 2 + (top_prob(u, 0.5) - 0.59) ** 2 + (top_prob(u, 0.1) - 0.95) ** 2

best = None
for seed in range(200):
    rng = np.random.default_rng(seed)
    x0 = rng.normal(0, 2, 3)
    r = minimize(loss, x0, method="Nelder-Mead")
    if best is None or r.fun < best.fun:
        best = r
u = np.array([best.x[0], best.x[1], best.x[2], 0.0])
print("反推得到的 logits u =", np.round(u, 4))
print("拟合残差 =", best.fun)
print()
print(f"{'τ':>8} | " + " | ".join(f"{w:>8}" for w in WORDS) + " | top概率")
for tau in [0.01, 0.1, 0.2, 0.5, 1.0, 2.0, 100.0]:
    p = softmax(u / tau)
    print(f"{tau:>8} | " + " | ".join(f"{x:>8.4f}" for x in p) + f" | {p[0]:.4f}")
print()
print("校验教材标定点:")
print(f"  τ=1.0  top={top_prob(u,1.0):.3f} (教材: 0.44)")
print(f"  τ=0.5  top={top_prob(u,0.5):.3f} (教材: 0.59)")
print(f"  τ=0.1  top={top_prob(u,0.1):.3f} (教材: 0.95)")
print()
# τ→0 与 τ→∞ 两个极限
print("极限行为:")
print(f"  τ=0.01 时 top={top_prob(u,0.01):.6f}  → 1 （贪心/argmax）")
print(f"  τ=100   时 top={top_prob(u,100):.6f}  → 1/4=0.25 （均匀分布/纯随机）")
