"""lab03: "深度买到了什么"的对照实验（最终版）

同一任务（XOR），三组对照，tanh 隐藏单元 + MSE，全批量梯度下降，lr=0.1：
  A. 逻辑回归（0 隐藏层）[2→1]      —— 0 隐藏层：永远学不会（XOR 线性不可分）
  B. MLP 1 隐层×2 神经元 [2-2-1]    —— 理论可表示（Goodfellow 最小解），实际很难学到
  C. MLP 更深 [2-4-4-1]             —— 学得又快又稳

结论量化呈现本文核心论点："能表示" ≠ "容易学到"，深度主要买后者。
10 个随机种子并行训练，报告成功率与收敛步数中位数。
"""
import numpy as np

SEEDS = 10
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=float)
Y = np.array([[0], [1], [1], [0]], dtype=float)
LR = 0.1
EPOCHS = 2000
THRESH = 1e-2


def run(layers):
    rng = np.random.default_rng(0)
    W, B = [], []
    for din, dout in zip(layers[:-1], layers[1:]):
        W.append(rng.normal(0, 1.0, (SEEDS, din, dout)))
        B.append(np.zeros((SEEDS, 1, dout)))
    n_params = sum(w.size // SEEDS + b.size // SEEDS for w, b in zip(W, B))

    solved = np.zeros(SEEDS, dtype=bool)
    steps = np.full(SEEDS, EPOCHS)
    for ep in range(1, EPOCHS + 1):
        A = np.broadcast_to(X, (SEEDS, *X.shape))
        Zs = []
        for i, (w, b) in enumerate(zip(W, B)):
            z = A @ w + b
            Zs.append(z)
            A = z if i == len(W) - 1 else np.tanh(z)
        loss = ((A - Y) ** 2).mean(axis=(1, 2))
        newly = (~solved) & (loss < THRESH)
        steps[newly] = ep
        solved |= loss < THRESH
        if solved.all():
            break
        d = 2 * (A - Y) / Y.size
        for i in reversed(range(len(W))):
            a_prev = Zs[i - 1] if i > 0 else np.broadcast_to(X, (SEEDS, *X.shape))
            dW = np.einsum("sbi,sbo->sio", a_prev, d)
            dB = d.sum(axis=1, keepdims=True)
            if i > 0:
                d = (d @ np.swapaxes(W[i], 1, 2)) * (1 - np.tanh(Zs[i - 1]) ** 2)
            W[i] -= LR * dW
            B[i] -= LR * dB
    return int(solved.sum()), steps, n_params


configs = [
    ("A. 逻辑回归（0 隐藏层）[2→1]", [2, 1]),
    ("B. MLP 1 隐层×2 神经元 [2-2-1]", [2, 2, 1]),
    ("C. MLP 更深 [2-4-4-1]", [2, 4, 4, 1]),
]

print(f"设置：tanh 隐藏单元，全批量梯度下降，lr={LR}，拟合阈值 MSE<{THRESH}，"
      f"{SEEDS} 个随机种子")
print(f"{'网络':<32}{'成功率':>10}{'收敛 epoch 中位数':>20}{'参数量':>8}")
for name, layers in configs:
    succ, steps, n_params = run(layers)
    med = int(np.median(steps[:succ])) if succ else "-"
    print(f"{name:<32}{succ:>6}/{SEEDS}{str(med):>20}{n_params:>8}")
    if 0 < succ <= 4:
        print(f"{'':<32}成功种子的 epoch：{sorted(int(s) for s in steps[:succ])}")
