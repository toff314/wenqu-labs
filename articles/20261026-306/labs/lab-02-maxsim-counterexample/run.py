"""lab-02: 单向量池化到底丢了什么？一个可手算的反例

构造两篇文档 A、B：它们的词元向量之和完全相同，因此任何
“先池化成一个向量、再算相似度”的模型（点积/余弦/平均相似度）
都会给它们完全相同的分数；但 MaxSim 能区分它们。

运行：python3 run.py 2>&1 | tee out.log
"""
import sys

import numpy as np


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v)


def maxsim(q: np.ndarray, doc: np.ndarray) -> float:
    return float((doc @ q).max())


def avg_sim(q: np.ndarray, doc: np.ndarray) -> float:
    return float((doc @ q).mean())


def pooled(doc: np.ndarray) -> np.ndarray:
    return unit(doc.mean(axis=0))


def main() -> int:
    np.set_printoptions(precision=4, suppress=True)
    print(f"python={sys.version.split()[0]} numpy={np.__version__}")

    a = np.array([1.0, 0.0])
    b = np.array([0.0, 1.0])
    c = np.array([0.6, 0.8])
    d = np.array([-0.8, 0.6])

    doc_a = np.stack([a, b, c, -c])
    doc_b = np.stack([a, b, d, -d])

    print("\n[vectors]  a=(1,0) b=(0,1) c=(0.6,0.8) d=(-0.8,0.6); c⊥d，均为单位向量")
    print("doc_a = [a, b, c, -c]")
    print("doc_b = [a, b, d, -d]")
    print(f"sum(doc_a)={doc_a.sum(axis=0)}  sum(doc_b)={doc_b.sum(axis=0)}")
    print(f"pooled(doc_a)={pooled(doc_a)}  pooled(doc_b)={pooled(doc_b)}")

    for name, q in [("q=c", c), ("q=d", d)]:
        pa, pb = pooled(doc_a), pooled(doc_b)
        print(f"\n[query] {name}")
        print(f"{'doc':<6}{'single(pooled·q)':>20}{'maxsim':>10}{'avg_sim':>10}")
        print(f"{'A':<6}{float(pa @ q):>20.4f}{maxsim(q, doc_a):>10.4f}{avg_sim(q, doc_a):>10.4f}")
        print(f"{'B':<6}{float(pb @ q):>20.4f}{maxsim(q, doc_b):>10.4f}{avg_sim(q, doc_b):>10.4f}")

    print("\n[conclusion]")
    print("1) 两篇文档的词元向量和相同 -> 池化后的单向量完全相同，")
    print("   单向量点积和平均相似度都无法区分 A/B。")
    print("2) MaxSim 对 q=c 给 A=1.0、B=0.8；对 q=d 给 A=0.6、B=1.0，")
    print("   排序发生翻转：它保留了“文档里是否存在一个与查询词元强匹配的词元”。")
    print("3) 但请注意：这个实验只证明 MaxSim 的表达力更强，")
    print("   不证明它在真实语料上一定更准——那取决于词元向量是否被训练成语境表示。")
    print("exit_code=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
