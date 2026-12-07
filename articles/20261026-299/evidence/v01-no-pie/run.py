"""Lab 1: 复现 SLP3 第 4 章「无馅饼」分类器。

构造一个 1,000,000 条推文的测试集，其中 100 条谈论馅饼（正类）。
演示：把所有样本判为负类的「愚蠢分类器」准确率高达 99.99%，
但精确率/召回率/F1 全部为 0。

同时扫描不同流行率（prevalence）下，「全部判负」策略的准确率，
回答一个问题：流行率低到什么程度，准确率这个指标就开始说谎。
"""
from math import log10


def trivial_classifier_metrics(total: int, positives: int):
    """全部判负的混淆矩阵指标。

    TN = total - positives, FP = 0, FN = positives, TP = 0
    """
    tn = total - positives
    fn = positives
    accuracy = (tn + 0) / total
    precision = 0.0 if (0 + 0) == 0 else 0 / (0 + 0)  # TP/(TP+FP) = 0/0
    recall = 0.0 if (0 + fn) == 0 else 0 / (0 + fn)
    f1 = 0.0
    return {
        "total": total,
        "positives": positives,
        "prevalence": positives / total,
        "TN": tn,
        "FN": fn,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "F1": f1,
    }


def decent_classifier_metrics(tp: int, fp: int, fn: int, tn: int):
    total = tp + fp + fn + tn
    accuracy = (tp + tn) / total
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "F1": f1,
    }


if __name__ == "__main__":
    print("=" * 72)
    print("场景：教材 4.9 节原例 —— 100 万条推文，100 条谈馅饼")
    print("=" * 72)
    m = trivial_classifier_metrics(total=1_000_000, positives=100)
    print(f"流行率 prevalence      = {m['prevalence']:.6f}  (1/{int(1/m['prevalence'])})")
    print(f"混淆矩阵: TN={m['TN']:,}  FN={m['FN']:,}  TP=0  FP=0")
    print(f"准确率 accuracy        = {m['accuracy']:.4%}")
    print(f"精确率 precision       = {m['precision']:.2f}  (0/0 未定义)")
    print(f"召回率 recall          = {m['recall']:.2f}")
    print(f"F1                     = {m['F1']:.2f}")

    print()
    print("=" * 72)
    print("扫描：全部判负策略的准确率 vs 流行率")
    print("=" * 72)
    print(f"{'流行率':>12} {'正例数(百万分之)':>16} {'全判负准确率':>12} {'流行率低一个量级，准确率多一个 9':>30}")
    for prev in [0.5, 0.1, 0.01, 1e-3, 1e-4, 1e-5, 1e-6]:
        nines = -log10(prev)  # 全判负的准确率 = 1 - prev，小数点后 9 的个数
        total = 1_000_000
        pos = max(1, int(total * prev))
        acc = (total - pos) / total
        print(f"{prev:>12.0e} {pos:>16,} {acc:>12.4%} {nines:>30.1f} 个 9")

    print()
    print("=" * 72)
    print("对照：一个「真正干活」的分类器（TP=92, FP=1500, FN=8, TN=998500）")
    print("=" * 72)
    d = decent_classifier_metrics(tp=92, fp=1500, fn=8, tn=998500)
    print(f"准确率 accuracy  = {d['accuracy']:.4%}   ← 比全判负的 99.99% 还低！")
    print(f"精确率 precision = {d['precision']:.4f}")
    print(f"召回率 recall    = {d['recall']:.4f}")
    print(f"F1               = {d['F1']:.4f}")
    print("结论：准确率的排序与业务价值的排序完全相反。")
