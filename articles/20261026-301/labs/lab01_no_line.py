"""lab01: 单个感知机无法拟合 XOR —— 穷举验证 + 穷举直线证明

复现 SLP3 第 6 章 §6.2 的结论：
1. AND / OR 可以被某个感知机完美拟合，XOR 不行。
2. 穷举所有整数权重 w1, w2 ∈ [-4,4], b ∈ [-4,4] 的感知机，
   统计能分别拟合 AND / OR / XOR 的感知机数量。
"""
import itertools
import numpy as np

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])


def perceptron(x, w, b):
    return (np.dot(x, w) + b > 0).astype(int)


targets = {
    "AND": np.array([0, 0, 0, 1]),
    "OR":  np.array([0, 1, 1, 1]),
    "XOR": np.array([0, 1, 1, 0]),
}

counts = {k: 0 for k in targets}
examples = {k: None for k in targets}

for w1, w2, b in itertools.product(range(-4, 5), repeat=3):
    w = (w1, w2)
    for name, y in targets.items():
        if np.array_equal(perceptron(X, w, b), y):
            counts[name] += 1
            if examples[name] is None:
                examples[name] = (w, b)

total = 9 ** 3
print(f"穷举感知机总数（w1,w2,b ∈ [-4,4] 的整数）：{total}")
for name in targets:
    pct = counts[name] / total * 100
    ex = f"w={examples[name][0]}, b={examples[name][1]}" if examples[name] else "（不存在）"
    print(f"  {name}: 能拟合的感知机 {counts[name]:4d} 个（{pct:5.2f}%），示例 {ex}")

print()
print("逐输入检查 AND 示例的判定过程（w=(1,1), b=-1）：")
w, b = examples["AND"]
for xi, yi in zip(X, targets["AND"]):
    z = np.dot(xi, w) + b
    print(f"  x={xi.tolist()}  z={w[0]}*{xi[0]}+{w[1]}*{xi[1]}+({b})={z:2d}  -> y={int(z > 0)}  (target {yi})")
