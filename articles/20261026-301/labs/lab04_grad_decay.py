"""lab04: 深度的代价 —— sigmoid vs tanh vs ReLU 的梯度衰减对比

构造一个 8 层全连接网络（每层 16 维，He 初始化），
从输出端注入单位梯度反向传播，统计梯度范数从输出层传到第 1 层
衰减了多少倍。直接回答教材 §6.1 末尾的问题：为什么 sigmoid 会梯度消失，
为什么 ReLU 成了深网标配，以及"深"不是免费的。
"""
import numpy as np

rng = np.random.default_rng(7)
DEPTH = 8
DIM = 16
x = rng.normal(size=(1, DIM))

for act_name, act, act_grad in [
    ("sigmoid",
     lambda z: 1 / (1 + np.exp(-z)),
     lambda a: a * (1 - a)),
    ("tanh",
     np.tanh,
     lambda a: 1 - a ** 2),
    ("ReLU",
     lambda z: np.maximum(z, 0),
     lambda a: (a > 0).astype(float)),
]:
    a = x
    activations = [a]
    weights = []
    for _ in range(DEPTH):
        w = rng.normal(0, np.sqrt(2 / DIM), (DIM, DIM))
        weights.append(w)
        a = act(a @ w)
        activations.append(a)

    grad = np.ones_like(a)
    out_norm = np.linalg.norm(grad)
    for i in reversed(range(DEPTH)):
        grad = (grad @ weights[i].T) * act_grad(activations[i + 1])
    ratio = np.linalg.norm(grad) / out_norm
    print(f"{act_name:>8}: 反向到第 1 层时梯度范数 / 输出层 = {ratio:.2e}"
          f"（衰减约 {1 / ratio:,.0f} 倍）")
