"""生成文章插图：fig1 XOR 的线性不可分 + fig2 隐藏层折叠。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for f in font_manager.findSystemFonts(fontpaths=["/usr/share/fonts/google-noto-cjk"]):
    try:
        font_manager.fontManager.addfont(f)
    except Exception:
        pass
import numpy as np

plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC"]
plt.rcParams["axes.unicode_minus"] = False

X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
POS = [1, 2]   # XOR 输出为 1 的点

# ---------- fig1: AND / OR / XOR 决策边界 ----------
fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))

def draw(ax, pos, title, line=None):
    for i, (x1, x2) in enumerate(X):
        is_pos = i in pos
        ax.scatter(x1, x2, s=420, c="#d62728" if is_pos else "white",
                   edgecolors="#333", linewidths=2, zorder=3,
                   marker="o")
        ax.annotate(f"({x1},{x2})", (x1, x2), textcoords="offset points",
                    xytext=(0, 22), ha="center", fontsize=11)
    if line is not None:
        xs = np.linspace(-0.4, 1.4, 10)
        ax.plot(xs, line(xs), "--", c="#1f77b4", lw=2.2)
    ax.set_xlim(-0.45, 1.45); ax.set_ylim(-0.55, 1.55)
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
    ax.set_title(title, fontsize=14)
    ax.grid(alpha=0.25)

draw(axes[0], [3], "AND：一条直线就够", lambda x: 1.5 - x)
draw(axes[1], [1, 2, 3], "OR：一条直线就够", lambda x: 0.5 - x)
draw(axes[2], POS, "XOR：画不出这条直线")
axes[2].annotate("两个正例 (0,1)(1,0)\n被两个负例隔开", xy=(0.5, 0.6),
                 fontsize=11, ha="center", color="#d62728")
fig.suptitle("感知机的决策边界是一条直线：AND / OR 线性可分，XOR 不是（SLP3 图 6.5）",
             fontsize=13, y=1.02)
fig.tight_layout()
fig.savefig("/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261026/301/figs/fig1_xor_boundary.png",
            dpi=160, bbox_inches="tight")
plt.close(fig)

# ---------- fig2: 隐藏层折叠前后 ----------
fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))

H = {tuple(x): h for x, h in zip(X, [[0, 0], [1, 0], [1, 0], [2, 1]])}

ax = axes[0]
for i, (x1, x2) in enumerate(X):
    is_pos = i in POS
    ax.scatter(x1, x2, s=420, c="#d62728" if is_pos else "white",
               edgecolors="#333", linewidths=2, zorder=3)
    ax.annotate(f"x=({x1},{x2})", (x1, x2), textcoords="offset points",
                xytext=(0, 20), ha="center", fontsize=11)
ax.set_title("输入空间 x：线性不可分", fontsize=14)
ax.set_xlim(-0.5, 2.5); ax.set_ylim(-0.6, 1.7)
ax.set_xticks([0, 1, 2]); ax.set_yticks([0, 1])
ax.grid(alpha=0.25)

ax = axes[1]
offsets = {(0, 0): (0, 0), (0, 1): (0, 0), (1, 0): (0, 0), (1, 1): (0, 0)}
labels = {(0, 0): "h=(0,0)\n来自 (0,0)", (1, 0): "h=(1,0)\n来自 (0,1) 与 (1,0)",
          (2, 1): "h=(2,1)\n来自 (1,1)"}
drawn = set()
for (x1, x2), h in H.items():
    key = tuple(h)
    is_pos = (x1, x2) in [(0, 1), (1, 0)]
    if key == (1, 0):
        if key in drawn:
            continue
        drawn.add(key)
    ax.scatter(h[0], h[1], s=420, c="#d62728" if is_pos else "white",
               edgecolors="#333", linewidths=2, zorder=3)
    ax.annotate(labels[key], tuple(h), textcoords="offset points",
                xytext=(0, 20), ha="center", fontsize=11)
# 折叠线 + 最终决策线
ax.annotate("", xy=(1.05, 0.3), xytext=(0.15, 0.75),
            arrowprops=dict(arrowstyle="->", color="#888", lw=1.6))
ax.annotate("", xy=(1.0, 0.3), xytext=(0.0, -0.02),
            arrowprops=dict(arrowstyle="->", color="#888", lw=1.6))
xs = np.linspace(-0.3, 2.4, 10)
ax.plot(xs, 0.5 * xs, "--", c="#1f77b4", lw=2.2)
ax.annotate("y = h1 − 2·h2 = 0.5\n即一条直线", xy=(1.9, 0.95), fontsize=11, color="#1f77b4")
ax.set_title("隐藏空间 h：一条直线就够（SLP3 图 6.7）", fontsize=14)
ax.set_xlim(-0.5, 2.5); ax.set_ylim(-0.6, 1.7)
ax.set_xticks([0, 1, 2]); ax.set_yticks([0, 1])
ax.set_xlabel("h1"); ax.set_ylabel("h2")
ax.grid(alpha=0.25)

fig.suptitle("隐藏层做的事：把两个正例折叠到同一点，再把问题折成线性可分", fontsize=13, y=1.02)
fig.tight_layout()
fig.savefig("/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261026/301/figs/fig2_hidden_fold.png",
            dpi=160, bbox_inches="tight")
plt.close(fig)
print("figs saved")
