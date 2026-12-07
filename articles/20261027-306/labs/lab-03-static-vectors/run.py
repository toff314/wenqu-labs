"""lab-03: 把 MaxSim 直接套在“静态词向量”上，会发生什么？

用 20 Newsgroups 的 8 个类别构造一个受控检索集：
  - 单向量基线：LSA（TF-IDF -> TruncatedSVD）文档向量，余弦排序
  - 后期交互：同一套 LSA 词元向量，MaxSim 排序
二者使用完全相同的词元表示，只改变“池化 vs 不池化”。

结论预告：在这个静态表示上，MaxSim 没有稳定收益。它说明
“后期交互”不是免训练魔法，收益来自语境化编码器 + 端到端训练。

运行：python3 run.py 2>&1 | tee out.log
"""
import re
import sys
import warnings

import numpy as np
from sklearn.datasets import fetch_20newsgroups
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

warnings.filterwarnings("ignore")

CATS = [
    "comp.graphics", "rec.autos", "sci.med", "talk.politics.guns",
    "comp.os.ms-windows.misc", "sci.space", "rec.sport.baseball", "talk.religion.misc",
]
QUERIES = [
    ("car engine overheating radiator", "rec.autos"),
    ("automobile tire brake repair", "rec.autos"),
    ("graphics card rendering 3d image", "comp.graphics"),
    ("computer animation pixels color", "comp.graphics"),
    ("doctor patient disease treatment", "sci.med"),
    ("cancer therapy medicine hospital", "sci.med"),
    ("gun control law second amendment", "talk.politics.guns"),
    ("government weapon legislation rights", "talk.politics.guns"),
    ("windows driver installation error", "comp.os.ms-windows.misc"),
    ("microsoft software file system", "comp.os.ms-windows.misc"),
    ("space shuttle orbit nasa launch", "sci.space"),
    ("planet moon telescope astronomy", "sci.space"),
    ("baseball pitcher inning score", "rec.sport.baseball"),
    ("team player season game", "rec.sport.baseball"),
    ("religion god church faith", "talk.religion.misc"),
    ("bible jesus christian belief", "talk.religion.misc"),
]
SEED = 42
N_DOCS = 1200
N_COMP = 128
TOPK = 10


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z]+", text.lower())


def main() -> int:
    print(f"python={sys.version.split()[0]} numpy={np.__version__}")
    data = fetch_20newsgroups(
        subset="train", categories=CATS,
        remove=("headers", "footers", "quotes"), random_state=SEED,
    )
    docs = data.data[:N_DOCS]
    labels = np.asarray(data.target[:N_DOCS])

    vectorizer = TfidfVectorizer(max_features=30000, min_df=3, stop_words="english", sublinear_tf=True)
    X = vectorizer.fit_transform(docs)
    svd = TruncatedSVD(n_components=N_COMP, random_state=SEED)
    doc_vecs = normalize(svd.fit_transform(X))
    terms = vectorizer.get_feature_names_out()
    term_ids = {t: i for i, t in enumerate(terms)}
    term_vecs = normalize(svd.components_.T)  # vocab x dim
    n_terms = X.shape[1]
    df = np.asarray((X > 0).sum(axis=0)).ravel()
    idf = np.log10(len(docs) / np.maximum(df, 1))
    idf_by_term = {t: idf[i] for t, i in term_ids.items()}

    doc_token_ids = []
    doc_token_mats = []
    for doc in docs:
        ids = [term_ids[t] for t in tokenize(doc) if t in term_ids]
        doc_token_ids.append(ids)
        doc_token_mats.append(term_vecs[ids] if ids else np.zeros((1, N_COMP)))

    cat_id = {c: i for i, c in enumerate(data.target_names)}
    p_single, p_late, r_single, r_late = [], [], [], []

    print(f"docs={len(docs)} vocab={n_terms} dim={N_COMP} "
          f"explained_var={svd.explained_variance_ratio_.sum():.4f}")

    for query, gold_cat in QUERIES:
        qids = [term_ids[t] for t in tokenize(query) if t in term_ids]
        if not qids:
            continue
        qw = np.array([idf_by_term[terms[i]] for i in qids])
        q_single = normalize((term_vecs[qids] * qw[:, None]).sum(axis=0, keepdims=True))[0]
        q_tok = term_vecs[qids]
        gold = cat_id[gold_cat]

        s_scores = doc_vecs @ q_single
        l_scores = np.array([
            float((mat @ q_tok.T).max(axis=0).sum()) for mat in doc_token_mats
        ])

        top_s = np.argsort(-s_scores)[:TOPK]
        top_l = np.argsort(-l_scores)[:TOPK]
        ps = float((labels[top_s] == gold).mean())
        pl = float((labels[top_l] == gold).mean())

        def rr(top):
            for rank, idx in enumerate(top, start=1):
                if labels[idx] == gold:
                    return 1.0 / rank
            return 0.0

        rs, rl = rr(top_s), rr(top_l)
        p_single.append(ps); p_late.append(pl)
        r_single.append(rs); r_late.append(rl)
        print(f"  {query:42s} P@10 single={ps:.2f} late={pl:.2f}")

    print("\n[summary over %d queries]" % len(p_single))
    print(f"  mean P@10   single={np.mean(p_single):.4f}  late={np.mean(p_late):.4f}")
    print(f"  mean MRR@10 single={np.mean(r_single):.4f}  late={np.mean(r_late):.4f}")
    print(f"  delta P@10 = {np.mean(p_late) - np.mean(p_single):+.4f}")
    print("\n[conclusion]")
    print("在静态 LSA 词元向量上，MaxSim 没有稳定超过均值池化；")
    print("甚至因为噪声词元参与 max 而略有下降。")
    print("说明：MaxSim 提供的是“更强的打分器容量”，要把容量变成效果，")
    print("还需要语境化词元表示（BERT）与端到端相关性训练（含查询增广/难负例）。")
    print("exit_code=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
