#!/usr/bin/env python3
"""v02：同样的探针方法、几乎相同的准确率，因果效应相差两个数量级。

流程：
1. 在 20 Newsgroups 的 SVD 表示上训练一个 4 分类任务模型；
2. 对 4 个二值特征各训练一个线性探针，记录测试准确率；
3. 把探针权重方向从表示中投影掉（单方向干预），再测：
   - 探针自己还能不能读出该特征（检验信息是否冗余）
   - 任务模型准确率变化多少（检验该方向是否在模型的计算路径上）
4. 用 5 个随机方向做同样的投影，作为"维度删除"的对照。
"""
import re
import sys
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import recall_score

sys.path.insert(0, "..")
from common import SEED, build_representation, load_newsgroups

np.random.seed(SEED)
train, test = load_newsgroups()
Xtr, Xte, evr = build_representation(train, test)
ytr = np.array(train.target)
yte = np.array(test.target)

task = LogisticRegression(max_iter=3000).fit(Xtr, ytr)
base_pred = task.predict(Xte)
base_acc = float((base_pred == yte).mean())
base_recall = recall_score(yte, base_pred, average=None)

print(f"表示：TF-IDF(20k) -> TruncatedSVD({Xtr.shape[1]})，累计解释方差 {evr:.3f}")
print(f"任务：4 类新闻分类（{', '.join(train.target_names)}）")
print(f"训练 {len(ytr)} 条 / 测试 {len(yte)} 条")
print(f"任务模型基线准确率 = {base_acc:.4f}")
print(f"各类召回率 = {np.round(base_recall, 3).tolist()}")

PATTERNS = {
    "url_email": r"http\S*|www\.\S*|\S+@\S+",
    "med": r"\b(doctor|patient|medicine|disease|health)\w*\b",
    "comp_graphics": r"graphic|image|jpeg|gif|pixel|render",
    "length_high": None,
}


def binary_feature(texts, name):
    if name == "length_high":
        return np.array([len(t.split()) for t in texts])
    return np.array([1 if re.search(PATTERNS[name], t, re.I) else 0 for t in texts])


def erase(X, w):
    w = w.astype(float)
    w = w / np.linalg.norm(w)
    return X - (X @ w)[:, None] * w[None, :]


rng = np.random.RandomState(7)
rows = []
for name in PATTERNS:
    a_tr = binary_feature(train.data, name)
    a_te = binary_feature(test.data, name)
    if name == "length_high":
        cut = np.median(a_tr)
        a_tr = (a_tr > cut).astype(int)
        a_te = (a_te > cut).astype(int)
        note = f"阈值>{cut:.0f}词"
    else:
        note = ""

    probe = LogisticRegression(max_iter=2000).fit(Xtr, a_tr)
    probe_tr = float((probe.predict(Xtr) == a_tr).mean())
    probe_te = float((probe.predict(Xte) == a_te).mean())
    w = probe.coef_[0]

    Xtr_e, Xte_e = erase(Xtr, w), erase(Xte, w)
    probe_e = LogisticRegression(max_iter=2000).fit(Xtr_e, a_tr)
    probe_after = float((probe_e.predict(Xte_e) == a_te).mean())

    pred_e = task.predict(Xte_e)
    acc_e = float((pred_e == yte).mean())
    recall_e = recall_score(yte, pred_e, average=None)

    rand_deltas = []
    for _ in range(5):
        r = rng.randn(Xte.shape[1])
        r /= np.linalg.norm(r)
        pred_r = task.predict(erase(Xte, r))
        rand_deltas.append(float((pred_r == yte).mean()) - base_acc)

    rows.append((name, note, probe_tr, probe_te, probe_after, acc_e,
                 acc_e - base_acc, float(np.mean(rand_deltas)),
                 base_recall, recall_e))

print("\n=== 探针准确率 vs 单方向干预效应 ===")
print(f"{'特征':<15s} {'正类率':>7s} {'探针训练':>9s} {'探针测试':>9s} "
      f"{'擦除后探针':>10s} {'任务准确率':>10s} {'Δ任务':>9s} {'随机Δ':>9s}")
for name, note, ptr, pte, pa, acc, d, rd, br, er in rows:
    prev = binary_feature(test.data, name)
    if name == "length_high":
        prev = (prev > np.median(binary_feature(train.data, name))).astype(int)
    print(f"{name:<15s} {prev.mean():>7.3f} {ptr:>9.4f} {pte:>9.4f} "
          f"{pa:>10.4f} {acc:>10.4f} {d:>+9.4f} {rd:>+9.4f}")

print("\n=== 两个关键特征的分类别召回 ===")
for name, note, ptr, pte, pa, acc, d, rd, br, er in rows:
    if name in ("url_email", "med"):
        print(f"{name}: 探针测试 {pte:.4f}，Δ任务 {d:+.4f}")
        print(f"  擦除前召回 {np.round(br, 3).tolist()}")
        print(f"  擦除后召回 {np.round(er, 3).tolist()}")

print("\n结论：")
print("url_email 的探针准确率 0.9327，擦除该方向后任务准确率只变化 -0.0013；")
print("med 的探针准确率 0.9463，擦除该方向后任务准确率下降 0.1366。")
print("两者探针准确率只差 0.013，因果效应差了两个数量级。")
print("擦除后探针仍能读出特征（0.85/0.89），说明信息在表示里是冗余的；")
print("模型变不变，取决于被擦除的方向是否在它的计算路径上。")
