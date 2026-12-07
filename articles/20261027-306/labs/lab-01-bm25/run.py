"""lab-01: 稀疏检索为什么会被“换个说法”击穿

从零实现 SLP3 第 11.1 节的 tf-idf 余弦与 BM25，在一个 6 篇文档的
受控语料上对比排序。目标不是刷分，而是把“词汇不匹配”变成可观察的输出。

运行：python3 run.py 2>&1 | tee out.log
"""
import math
import re
import sys

CORPUS = {
    "d1": "automobile motor temperature gauge rises when powerplant is hot radiator cooling",
    "d2": "car wash soap wax vacuum interior detailing",
    "d3": "engine oil change filter maintenance schedule",
    "d4": "bicycle chain repair tire pressure",
    "d5": "how to cool down a car engine when the temperature warning light comes on",
    "d6": "auto mechanic diagnosis overheating cooling system thermostat",
}
QUERIES = ["car engine overheating", "car wash"]


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z]+", text.lower())


def build_index(docs: dict[str, str]):
    doc_tokens = {k: tokenize(v) for k, v in docs.items()}
    df: dict[str, int] = {}
    for toks in doc_tokens.values():
        for t in set(toks):
            df[t] = df.get(t, 0) + 1
    return doc_tokens, df


def tfidf_weights(tokens: list[str], df: dict[str, int], n_docs: int) -> dict[str, float]:
    counts: dict[str, int] = {}
    for t in tokens:
        counts[t] = counts.get(t, 0) + 1
    weights = {}
    for t, c in counts.items():
        tf = 1.0 + math.log10(c) if c > 0 else 0.0
        idf = math.log10(n_docs / df[t])
        weights[t] = tf * idf
    return weights


def cosine(q: dict[str, float], d: dict[str, float]) -> float:
    dot = sum(q[t] * d.get(t, 0.0) for t in q)
    qn = math.sqrt(sum(v * v for v in q.values()))
    dn = math.sqrt(sum(v * v for v in d.values()))
    return dot / (qn * dn) if qn and dn else 0.0


def bm25_scores(query: str, doc_tokens: dict[str, list[str]], df: dict[str, int],
                k1: float = 1.2, b: float = 0.75) -> dict[str, float]:
    n_docs = len(doc_tokens)
    avgdl = sum(len(t) for t in doc_tokens.values()) / n_docs
    q_terms = tokenize(query)
    out = {}
    for doc_id, toks in doc_tokens.items():
        counts: dict[str, int] = {}
        for t in toks:
            counts[t] = counts.get(t, 0) + 1
        score = 0.0
        for t in q_terms:
            if t not in df or counts.get(t, 0) == 0:
                continue
            idf = math.log10(n_docs / df[t])
            tf = counts[t]
            denom = tf + k1 * (1 - b + b * len(toks) / avgdl)
            score += idf * (tf * (k1 + 1) / denom)
        out[doc_id] = score
    return out


def main() -> int:
    print(f"python={sys.version.split()[0]}")
    print(f"docs={len(CORPUS)} queries={len(QUERIES)}")
    doc_tokens, df = build_index(CORPUS)
    n_docs = len(CORPUS)
    print("\n[corpus]")
    for k, v in CORPUS.items():
        print(f"  {k}: {v}")

    for query in QUERIES:
        q_tokens = tokenize(query)
        q_w = tfidf_weights(q_tokens, df, n_docs)
        tfidf = {d: cosine(q_w, tfidf_weights(toks, df, n_docs))
                 for d, toks in doc_tokens.items()}
        bm25 = bm25_scores(query, doc_tokens, df)
        overlap = {d: len(set(q_tokens) & set(toks)) for d, toks in doc_tokens.items()}

        print(f"\n[query] {query!r}")
        print(f"{'doc':<4}{'overlap':>8}{'tfidf':>10}{'bm25':>10}  text")
        for d in sorted(CORPUS, key=lambda x: bm25[x], reverse=True):
            print(f"{d:<4}{overlap[d]:>8}{tfidf[d]:>10.4f}{bm25[d]:>10.4f}  {CORPUS[d][:58]}")
        top_bm25 = max(CORPUS, key=lambda x: bm25[x])
        top_tfidf = max(CORPUS, key=lambda x: tfidf[x])
        print(f"  -> tf-idf top: {top_tfidf} | BM25 top: {top_bm25}")

    print("\n[conclusion]")
    print("q='car engine overheating': d1 是同义改写（automobile/motor/powerplant/radiator），")
    print("与查询零词项重叠，稀疏打分给它 0；d2 只因含 'car' 就被排到前面。")
    print("q='car wash': 词项完全命中，BM25 正确把 d2 排第一。")
    print("exit_code=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
