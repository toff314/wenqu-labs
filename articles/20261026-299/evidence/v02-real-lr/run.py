"""Lab 2: 真实数据上的证据 —— 用 sklearn 在极端倾斜数据上训逻辑回归，
演示「默认 0.5 阈值」与「按 F1 调阈值」的差距，
并验证：在极端流行率下，「全部判负」的准确率可以反超真正干活的模型。

数据集：20 Newsgroups，正类 = comp.graphics，负类 = 其余 19 组，
通过下采样把流行率压到 ~0.5%（模拟真实世界的稀有事件检测）。
"""
from sklearn.datasets import fetch_20newsgroups
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import numpy as np

POS = "comp.graphics"
PREVALENCE = 0.005

train = fetch_20newsgroups(subset="train", remove=("headers", "footers", "quotes"))
test = fetch_20newsgroups(subset="test", remove=("headers", "footers", "quotes"))

y_train_all = np.array([1 if train.target_names[i] == POS else 0 for i in train.target])
y_test_all = np.array([1 if test.target_names[i] == POS else 0 for i in test.target])


def subsample(X_idx, y, prevalence, seed=42):
    """保持负类全集，按下采样正类达到目标流行率。返回选中的索引。"""
    rng = np.random.RandomState(seed)
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    n_pos = max(10, int(len(neg_idx) * prevalence / (1 - prevalence)))
    keep_pos = rng.choice(pos_idx, size=min(n_pos, len(pos_idx)), replace=False)
    return np.sort(np.concatenate([keep_pos, neg_idx]))


tr_idx = subsample(np.arange(len(y_train_all)), y_train_all, PREVALENCE)
te_idx = subsample(np.arange(len(y_test_all)), y_test_all, PREVALENCE, seed=7)

X_train_texts = [train.data[i] for i in tr_idx]
y_train = y_train_all[tr_idx]
X_test_texts = [test.data[i] for i in te_idx]
y_test = y_test_all[te_idx]

print(f"训练集 {len(y_train):,} 条，正类 {y_train.sum():,} 条 (流行率 {y_train.mean():.4f})")
print(f"测试集 {len(y_test):,} 条，正类 {y_test.sum():,} 条 (流行率 {y_test.mean():.4f})")

vec = TfidfVectorizer(max_features=20000, min_df=2, stop_words="english")
X_train = vec.fit_transform(X_train_texts)
X_test = vec.transform(X_test_texts)

clf = LogisticRegression(max_iter=1000, C=1.0, class_weight="balanced")
clf.fit(X_train, y_train)
proba = clf.predict_proba(X_test)[:, 1]


def report(y_true, y_pred, title):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    f1 = f1_score(y_true, y_pred)
    print(f"\n--- {title} ---")
    print(f"混淆矩阵: TP={tp}  FP={fp}  FN={fn}  TN={tn}")
    print(f"accuracy  = {accuracy_score(y_true, y_pred):.4f}")
    print(f"precision = {precision_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"recall    = {recall_score(y_true, y_pred, zero_division=0):.4f}")
    print(f"F1        = {f1:.4f}")


report(y_test, (proba > 0.5).astype(int), "策略 A：默认阈值 0.5")

# 开发集上按 F1 选阈值（用训练集的一部分模拟开发集）
dev_proba = clf.predict_proba(X_train[:2000])[:, 1]
dev_y = y_train[:2000]
best_t, best_f1 = 0.5, 0.0
for t in np.arange(0.02, 0.96, 0.01):
    f1 = f1_score(dev_y, (dev_proba > t).astype(int), zero_division=0)
    if f1 > best_f1:
        best_f1, best_t = f1, t
print(f"\n开发集上最优阈值 t* = {best_t:.2f} (dev F1 = {best_f1:.4f})")
report(y_test, (proba > best_t).astype(int), f"策略 B：F1 最优阈值 {best_t:.2f}")

report(y_test, np.zeros_like(y_test), "策略 C：全部判负（「无馅饼」分类器）")

# 排序对比
rows = [
    ("默认阈值 0.5", accuracy_score(y_test, (proba > 0.5).astype(int)),
     f1_score(y_test, (proba > 0.5).astype(int))),
    (f"F1 调阈值 {best_t:.2f}", accuracy_score(y_test, (proba > best_t).astype(int)),
     f1_score(y_test, (proba > best_t).astype(int))),
    ("全部判负", accuracy_score(y_test, np.zeros_like(y_test)),
     f1_score(y_test, np.zeros_like(y_test))),
]
rows_by_acc = sorted(rows, key=lambda r: r[1], reverse=True)
rows_by_f1 = sorted(rows, key=lambda r: r[2], reverse=True)
print("\n=== 排序对比 ===")
print("按 accuracy 排序: " + " > ".join(f"{n}({a:.4f})" for n, a, _ in rows_by_acc))
print("按 F1       排序: " + " > ".join(f"{n}({f:.4f})" for n, _, f in rows_by_f1))
if rows_by_acc[0][0] != rows_by_f1[0][0]:
    print(">>> 两个排行榜的第一名不是同一个模型 —— 准确率这个裁判，判错了。")
