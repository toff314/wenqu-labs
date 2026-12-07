#!/usr/bin/env python3
"""v01：探针准确率可以被探针容量"买"出来。

随机标签与输入无关。若高容量探针仍能在训练集上拿到接近 100% 的准确率，
而在测试集上回落到随机水平，那么单看"探针准确率 95%"就没有任何意义——
必须先减去对照任务（control task）的准确率。

同时给出一个真实特征（文档长度分桶）的探针准确率作为对照。
"""
import sys
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

sys.path.insert(0, "..")
from common import (SEED, build_representation, length_feature,
                    load_newsgroups, summarize)

np.random.seed(SEED)
train, test = load_newsgroups()
Xtr, Xte, evr = build_representation(train, test)
print(f"表示：TF-IDF(20k) -> TruncatedSVD({Xtr.shape[1]})，累计解释方差 {evr:.3f}")
print(f"训练集 {Xtr.shape}  测试集 {Xte.shape}")

rng = np.random.RandomState(SEED)
y_rand_tr = rng.randint(0, 2, size=len(Xtr))
y_rand_te = rng.randint(0, 2, size=len(Xte))
print(f"随机标签正类比例：train={y_rand_tr.mean():.3f} test={y_rand_te.mean():.3f}")

probes = {
    "线性逻辑回归": LogisticRegression(max_iter=2000, C=1.0),
    "1-最近邻": KNeighborsClassifier(n_neighbors=1),
    "RBF-SVM (C=10)": SVC(kernel="rbf", C=10, gamma="scale"),
}

print("\n=== 对照任务：随机标签（信息量为 0）===")
print(f"{'探针':<18s} {'训练准确率':>10s} {'测试准确率':>10s}")
control_te = {}
for name, probe in probes.items():
    probe.fit(Xtr, y_rand_tr)
    tr = float((probe.predict(Xtr) == y_rand_tr).mean())
    te = float((probe.predict(Xte) == y_rand_te).mean())
    control_te[name] = te
    print(f"{name:<18s} {tr:>10.4f} {te:>10.4f}")

print("\n=== 真实特征：文档长度是否高于训练集中位数 ===")
len_tr = length_feature(train.data)
len_te = length_feature(test.data)
cut = float(np.median(len_tr))
y_len_tr = (len_tr > cut).astype(int)
y_len_te = (len_te > cut).astype(int)
print(f"中位数阈值 = {cut:.1f} 词；正类比例 train={y_len_tr.mean():.3f} test={y_len_te.mean():.3f}")
print(f"{'探针':<18s} {'训练准确率':>10s} {'测试准确率':>10s} {'选择性':>8s}")
for name, probe in probes.items():
    probe.fit(Xtr, y_len_tr)
    tr = float((probe.predict(Xtr) == y_len_tr).mean())
    te = float((probe.predict(Xte) == y_len_te).mean())
    sel = te - control_te[name]
    print(f"{name:<18s} {tr:>10.4f} {te:>10.4f} {sel:>8.4f}")

print("\n结论：")
print("1) 对零信息的随机标签，1-NN 与 RBF-SVM 都能把训练准确率推到接近 1，")
print("   测试准确率却回到 0.5 左右。高准确率完全来自探针 memorise，不是表示。")
print("2) 对真实特征，不同探针给出的测试准确率也不同；'探针准确率' 是")
print("   (表示, 探针容量, 数据量) 三者的联合属性，不是表示本身的属性。")
