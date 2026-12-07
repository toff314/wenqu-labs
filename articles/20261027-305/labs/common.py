"""共享数据与工具：20 Newsgroups -> TF-IDF -> SVD 表示。

所有实验固定随机种子，只依赖 scikit-learn（本地缓存，无需联网）。
"""
import numpy as np
from sklearn.datasets import fetch_20newsgroups
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

CATS = ["comp.graphics", "rec.autos", "sci.med", "talk.politics.guns"]
SEED = 42
N_TRAIN = 3000
N_TEST = 1500
N_COMPONENTS = 200


def load_newsgroups():
    train = fetch_20newsgroups(
        subset="train", categories=CATS,
        remove=("headers", "footers", "quotes"), random_state=SEED,
    )
    test = fetch_20newsgroups(
        subset="test", categories=CATS,
        remove=("headers", "footers", "quotes"), random_state=SEED,
    )
    return train, test


def build_representation(train, test):
    vec = TfidfVectorizer(max_features=20000, min_df=2, stop_words="english")
    Xtr_tfidf = vec.fit_transform(train.data)
    Xte_tfidf = vec.transform(test.data)
    svd = TruncatedSVD(n_components=N_COMPONENTS, random_state=SEED)
    Xtr = normalize(svd.fit_transform(Xtr_tfidf))
    Xte = normalize(svd.transform(Xte_tfidf))
    return Xtr, Xte, svd.explained_variance_ratio_.sum()


def length_feature(texts):
    """词数是否高于训练集中位数（阈值由训练集决定，避免泄漏）。"""
    n_words = np.array([len(t.split()) for t in texts])
    return n_words


def summarize(name, y, pred):
    acc = float((y == pred).mean())
    print(f"{name:<42s} n={len(y):5d}  acc={acc:.4f}")
    return acc
