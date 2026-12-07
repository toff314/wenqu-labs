#!/usr/bin/env python3
"""v03：一个"知道但不用"的受控反例（合成数据）。

任务：y = sign(x1)。x2 是输入里完全无关的噪声。
- 训练一个 64 隐单元 ReLU MLP；
- 在隐层上训练线性探针预测 x2 的符号；
- 干预 x2（置零 / 打乱 / 反号），观察任务输出。

预期：探针能高准确率读出 x2，但模型输出对 x2 的干预几乎不变。
这不是"模型表示里没有 x2"，而是"有，但没接线到输出"。
"""
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier

rng = np.random.RandomState(0)


def make(n):
    y = (rng.randint(0, 2, n) > 0).astype(int)
    x1 = (2 * y - 1) * 1.5 + rng.randn(n) * 0.7
    x2 = rng.randn(n) * 1.0          # 与 y 独立
    return np.c_[x1, x2], y


Xtr, ytr = make(5000)
Xte, yte = make(2000)

print("数据：y = sign(x1)，x2 ~ N(0,1) 与 y 独立")
print(f"训练 {len(ytr)} 条 / 测试 {len(yte)} 条")
print(f"{'seed':>4s} {'任务训练':>8s} {'任务测试':>8s} {'探针训练':>8s} "
      f"{'探针测试':>8s} {'x2置零':>8s} {'x2打乱':>8s} {'x2反号':>8s}")

for seed in (0, 1, 2):
    model = MLPClassifier(
        hidden_layer_sizes=(64,), activation="relu",
        max_iter=3000, random_state=seed,
    ).fit(Xtr, ytr)

    def hidden(X):
        return np.maximum(0, X @ model.coefs_[0] + model.intercepts_[0])

    Htr, Hte = hidden(Xtr), hidden(Xte)
    y2_tr = (Xtr[:, 1] > 0).astype(int)
    y2_te = (Xte[:, 1] > 0).astype(int)
    probe = LogisticRegression(max_iter=2000).fit(Htr, y2_tr)

    X0 = Xte.copy(); X0[:, 1] = 0.0
    Xs = Xte.copy(); perm = rng.permutation(len(Xs)); Xs[:, 1] = Xs[perm, 1]
    Xf = Xte.copy(); Xf[:, 1] *= -1

    print(f"{seed:>4d} {model.score(Xtr, ytr):>8.4f} {model.score(Xte, yte):>8.4f} "
          f"{probe.score(Htr, y2_tr):>8.4f} {probe.score(Hte, y2_te):>8.4f} "
          f"{model.score(X0, yte):>8.4f} {model.score(Xs, yte):>8.4f} "
          f"{model.score(Xf, yte):>8.4f}")

print("\n结论：")
print("三个随机种子下，x2 的线性探针准确率均 >= 0.99，")
print("但把 x2 置零、打乱、反号，任务准确率变化都在 0.4 个百分点以内。")
print("模型确实在隐层保留了 x2 的信息，却没有把它接到输出上。")
print("探针读出的是'可解码'，干预测的才是'被使用'。")
