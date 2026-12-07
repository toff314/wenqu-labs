"""lab-04: 后期交互的“成本账单”——存储、FLOPs 与两阶段检索

不训练模型，只做可复现的成本测量：
  1) 8.8M passages 下单向量索引 vs 词元级多向量索引的存储体积
  2) numpy 实测：单向量打分 / 穷举 MaxSim / 单向量召回+MaxSim 重排
  3) 外推到全量集合，观察“交互税”到底有多贵

运行：python3 run.py 2>&1 | tee out.log
"""
import sys
import time

import numpy as np

SEED = 42
N_DOCS_SINGLE = 100_000
N_DOCS_MAXSIM = 20_000
DIM = 128
Q_LEN = 32
D_LEN = 80
SHORTLIST = 2_000
CHUNK = 500
REPEATS = 9


def median_time(fn, repeats: int = REPEATS) -> float:
    fn()
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return float(np.median(times))


def maxsim_scores(q: np.ndarray, docs: np.ndarray, chunk: int = CHUNK) -> np.ndarray:
    """q:(32,128), docs:(N,80,128) -> (N,)"""
    out = []
    for i in range(0, len(docs), chunk):
        block = docs[i:i + chunk]
        sims = q @ block.transpose(0, 2, 1)          # (b, 32, 80)
        out.append(sims.max(axis=2).sum(axis=1))
    return np.concatenate(out)


def storage_table() -> None:
    n_docs = 8_800_000
    n_tokens = 80
    print("\n[storage] 8.8M passages × 80 tokens (GiB, 1 GiB = 2^30 bytes)")
    print(f"{'scheme':<28}{'dims':>8}{'bytes/dim':>12}{'GiB':>10}")
    for name, dims, nbytes in [
        ("single vector (768d fp32)", 768, 4),
        ("single vector (128d fp32)", 128, 4),
        ("token vectors (128d fp32)", DIM, 4),
        ("token vectors (128d fp16)", DIM, 2),
        ("token vectors (64d fp16)", 64, 2),
        ("token vectors (32d fp16)", 32, 2),
    ]:
        vectors = n_docs * (1 if name.startswith("single") else n_tokens)
        gib = vectors * dims * nbytes / (1024 ** 3)
        print(f"{name:<28}{dims:>8}{nbytes:>12}{gib:>10.1f}")
    print("reference: vanilla ColBERT index 154 GiB; ColBERTv2 1/2-bit 16/25 GiB (paper-reported)")


def main() -> int:
    rng = np.random.default_rng(SEED)
    np.random.seed(SEED)
    print(f"python={sys.version.split()[0]} numpy={np.__version__}")
    print(f"dims={DIM} q_len={Q_LEN} doc_len={D_LEN} "
          f"N_single={N_DOCS_SINGLE} N_maxsim={N_DOCS_MAXSIM}")

    storage_table()

    q = rng.normal(size=(DIM,)).astype(np.float32)
    q = q / np.linalg.norm(q)
    doc_vecs = rng.normal(size=(N_DOCS_SINGLE, DIM)).astype(np.float32)
    doc_vecs /= np.linalg.norm(doc_vecs, axis=1, keepdims=True)

    tok_docs = rng.normal(size=(N_DOCS_MAXSIM, D_LEN, DIM)).astype(np.float32)
    tok_docs /= np.linalg.norm(tok_docs, axis=2, keepdims=True)
    q_tok = rng.normal(size=(Q_LEN, DIM)).astype(np.float32)
    q_tok /= np.linalg.norm(q_tok, axis=1, keepdims=True)

    t_single = median_time(lambda: doc_vecs @ q)
    t_maxsim = median_time(lambda: maxsim_scores(q_tok, tok_docs))

    # 两阶段：先单向量召回 2000，再对候选做 MaxSim
    # 说明：合成分支只有 20k 组词元向量，这里用取模把 100k 的候选映射回该池，
    # 只影响 gather 的索引值，不影响被测量的计算形状。
    def two_stage():
        scores = doc_vecs @ q
        top = np.argpartition(-scores, SHORTLIST)[:SHORTLIST]
        return maxsim_scores(q_tok, tok_docs[top % N_DOCS_MAXSIM])

    t_two = median_time(two_stage)

    print("\n[latency] numpy float32, single process (BLAS threads not pinned, median of %d runs)" % REPEATS)
    print(f"{'stage':<42}{'docs':>10}{'ms':>10}{'ms/doc(μs)':>14}")
    for name, n, t in [
        ("single-vector full scan (100k)", N_DOCS_SINGLE, t_single),
        ("exhaustive MaxSim (20k)", N_DOCS_MAXSIM, t_maxsim),
        ("two-stage: 100k -> 2k -> MaxSim", N_DOCS_SINGLE, t_two),
    ]:
        print(f"{name:<42}{n:>10}{t * 1000:>10.2f}{t / n * 1e6:>14.2f}")

    per_doc_maxsim = t_maxsim / N_DOCS_MAXSIM
    est_100k = per_doc_maxsim * N_DOCS_SINGLE
    est_8m = per_doc_maxsim * 8_800_000
    print(f"[projection] exhaustive MaxSim over 100k: {est_100k * 1000:.1f} ms/query "
          f"(two-stage measured {t_two * 1000:.1f} ms)")
    print(f"\n[extrapolation] exhaustive MaxSim over 8.8M: {est_8m:.1f} s/query "
          f"({est_8m / 60:.1f} min)")
    print(f"[extrapolation] single-vector over 8.8M: "
          f"{t_single / N_DOCS_SINGLE * 8_800_000 * 1000:.1f} ms/query")

    flops_single = 2 * N_DOCS_SINGLE * DIM
    flops_maxsim = 2 * N_DOCS_MAXSIM * Q_LEN * D_LEN * DIM
    ratio = (flops_maxsim / N_DOCS_MAXSIM) / (flops_single / N_DOCS_SINGLE)
    print(f"\n[flops] single={flops_single / 1e9:.2f} GFLOP, "
          f"maxsim(20k)={flops_maxsim / 1e9:.2f} GFLOP, "
          f"per-doc ratio={ratio:.0f}x")

    print("\n[conclusion]")
    print("1) 词元级索引的存储是同规模单向量索引的数十倍；")
    print("2) 穷举 MaxSim 的在线成本远高于单向量点积，8.8M 全量不可行；")
    print("3) 两阶段（ANN 召回 + 少量候选 MaxSim 重排）把成本压回可服务区间，")
    print("   这也是 PLAID / MUVERA / 生产向量库采用的路线。")
    print("exit_code=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
