"""lab02: 两层 ReLU 网络如何计算 XOR —— 隐藏层到底干了什么

按 Goodfellow et al. (2016) / SLP3 §6.2.1 的网络结构手算 + numpy 验证：
  h = ReLU(W x + b),  y = U h (+0)
并打印全部 4 个输入在输入空间 x 与隐藏空间 h 中的坐标，
验证教材图 6.7 的断言：x=[0,1] 与 x=[1,0] 在隐藏层被折叠到同一点 h=[1,0]。
"""
import numpy as np

np.set_printoptions(suppress=True)

# Goodfellow 图解中的 XOR 解（SLP3 图 6.6）：
#   h1 = ReLU(x1 + x2)          （只要有一个输入为 1 就激活）
#   h2 = ReLU(x1 + x2 - 1)      （只有两个都为 1 才激活）
#   y  = h1 - 2*h2              （把 [1,1] 点压回 0）
W = np.array([[1.0, 1.0], [1.0, 1.0]])
b = np.array([0.0, -1.0])
U = np.array([1.0, -2.0])

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
y_true = np.array([0, 1, 1, 0])

print("=== 前向计算：逐输入手动验证 ===")
H = []
for x in X:
    z = W @ x + b
    h = np.maximum(z, 0)          # ReLU
    y = U @ h
    H.append(h)
    print(f"x={x.tolist()}  z={z.tolist()}  h={h.tolist()}  y={y:.0f}  (target {y_true[len(H)-1]})")

H = np.array(H)

print()
print("=== 教材图 6.7 的核心断言：输入 -> 隐藏表示 ===")
for x, h in zip(X, H):
    print(f"  x={x.tolist()}  ->  h={h.tolist()}")

print()
print(f"x=[0,1] 与 x=[1,0] 在隐藏层是否重合：{np.array_equal(H[1], H[2])}")
print("=> 原本在输入空间线性不可分的两个正例，被隐藏层折叠到同一点，")
print("   在 h 空间中再用一条直线（U·h=0.5 即 h1 - 2*h2 = 0.5）即可分开。")
