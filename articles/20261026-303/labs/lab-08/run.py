"""Lab 08: GRPO 的组内归一化——另一个“常数消失”的故事。

RLVR（可验证奖励强化学习）不训练奖励模型，奖励是 0/1 的规则判定。
GRPO 对每个 prompt 采样一组 G 个回答，用组内均值/标准差归一化得到优势：
    A_i = (r_i - mean(r)) / (std(r) + eps)
本 lab 展示：
1. 同一组内，给所有奖励加同一个常数，优势完全不变；
2. 全对 / 全错组的标准差为 0，优势全为 0 —— 没有学习信号；
3. 不同奖励分布可以产生同一组优势（信息被压缩）。
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

np.random.seed(2026)
CHARTS = Path(__file__).resolve().parents[2] / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, ORANGE = "#4A90D9", "#E74C3C", "#27AE60", "#F39C12"


def grpo_adv(r, eps=1e-8):
    r = np.asarray(r, dtype=float)
    return (r - r.mean()) / (r.std() + eps)


print(f"numpy {np.__version__}")
print("=" * 78)
print("1) 三组 0/1 奖励，G=8：组内归一化后的优势")
print("-" * 78)
groups = {
    "交替": np.array([1, 0, 1, 0, 1, 0, 1, 0], dtype=float),
    "前半对": np.array([1, 1, 1, 1, 0, 0, 0, 0], dtype=float),
    "全对": np.ones(8),
    "全错": np.zeros(8),
}
for name, r in groups.items():
    a = grpo_adv(r)
    print(f"{name:<4} r={r.astype(int).tolist()}  mean={r.mean():.3f} std={r.std():.3f}")
    print(f"     A={np.round(a, 3).tolist()}")
print("\n注意：交替组和前半对组的优势完全相同 —— 组内归一化只保留相对次序，")
print("      丢掉了“奖励分布形状”这一信息。")

print()
print("=" * 78)
print("2) 常数平移不变性：所有奖励 +100，优势不变")
print("-" * 78)
r = groups["交替"]
a0 = grpo_adv(r)
a1 = grpo_adv(r + 100.0)
print(f"A(r)       = {np.round(a0, 6).tolist()}")
print(f"A(r + 100) = {np.round(a1, 6).tolist()}")
print(f"max|A(r) - A(r+100)| = {np.max(np.abs(a0 - a1)):.3e}")
print("原因：mean(r+c)=mean(r)+c，std(r+c)=std(r)，分子分母同时平移/不变。")

print()
print("=" * 78)
print("3) 连续奖励也能归一化（例如代码测试通过率 0~1）")
print("-" * 78)
r_cont = np.array([0.0, 0.25, 0.5, 0.75, 1.0, 0.5, 0.25, 0.0])
a_cont = grpo_adv(r_cont)
for ri, ai in zip(r_cont, a_cont):
    print(f"r={ri:.2f}  A={ai:+.4f}")
print(f"mean={r_cont.mean():.3f} std={r_cont.std():.3f} sum(A)={a_cont.sum():+.3e}")
print("sum(A)=0 是组内归一化的必然结果：正的样本被抬高，负的样本被压低，总量守恒。")

print()
print("=" * 78)
print("4) 全对/全错组：没有信号，DAPO 用动态采样把它们扔掉")
print("-" * 78)
for name in ["全对", "全错"]:
    r = groups[name]
    print(f"{name}: std={r.std():.3f}, A={np.round(grpo_adv(r), 3).tolist()}, 有效样本数={np.count_nonzero(np.abs(grpo_adv(r)) > 1e-8)}")
print("这就是为什么很多 RLVR 实现要过滤掉 pass@G=0 或 pass@G=1 的 prompt。")

# ---------- 图 8 ----------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
names = ["交替", "前半对", "全对", "全错"]
x = np.arange(len(names))
width = 0.36
for i, (name, r) in enumerate(groups.items()):
    a = grpo_adv(r)
    axes[0].bar(x[i] - width / 2, r.mean(), width, color=BLUE, alpha=0.75)
    axes[0].bar(x[i] + width / 2, a.mean(), width, color=GREEN, alpha=0.75)
axes[0].set_xticks(x)
axes[0].set_xticklabels(names)
axes[0].set_ylabel("均值")
axes[0].set_title("奖励均值 vs 优势均值（全对/全错优势为 0）")
axes[0].legend(["奖励均值", "优势均值"], fontsize=9)
axes[0].grid(axis="y", alpha=0.25)

axes[1].bar(np.arange(8) - 0.2, grpo_adv(groups["交替"]), 0.4, color=ORANGE, label="交替组")
axes[1].bar(np.arange(8) + 0.2, grpo_adv(groups["前半对"]), 0.4, color=BLUE, label="前半对组")
axes[1].axhline(0, color="#666666", lw=1)
axes[1].set_xlabel("组内样本编号")
axes[1].set_ylabel("优势 A_i")
axes[1].set_title("不同奖励分布，可以给出同一组优势")
axes[1].legend(fontsize=9)
axes[1].grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(CHARTS / "chart-08-grpo-advantage.png", dpi=200)
print(f"\n[chart] {CHARTS / 'chart-08-grpo-advantage.png'}")

print("\n[summary]", json.dumps({
    "adv_alternating": grpo_adv(groups["交替"]).round(6).tolist(),
    "adv_first_half": grpo_adv(groups["前半对"]).round(6).tolist(),
    "shift_max_abs_diff": float(np.max(np.abs(grpo_adv(groups["交替"]) - grpo_adv(groups["交替"] + 100)))),
    "all_pass_adv_abs_sum": float(np.abs(grpo_adv(groups["全对"])).sum()),
}, ensure_ascii=False))
