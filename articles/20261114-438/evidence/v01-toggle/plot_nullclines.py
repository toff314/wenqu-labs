"""Plot the toggle-switch nullclines to visualise why n=1 is not bistable."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for f in ["/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc",
          "/usr/share/fonts/google-noto-cjk/NotoSansCJK-DemiLight.ttc"]:
    try:
        font_manager.fontManager.addfont(f)
    except Exception:
        pass
plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

ALPHA = 5.0
u = np.linspace(0, 6, 600)

fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), dpi=160)
for ax, n in zip(axes, (1, 2)):
    v_null = ALPHA / (1 + u ** n)          # dv/dt = 0  => v = alpha/(1+u^n)
    # du/dt = 0 => u = alpha/(1+v^n) => v = (alpha/u - 1)^(1/n)
    with np.errstate(invalid="ignore"):
        u_null = np.where(u > 0, (ALPHA / u - 1), np.nan)
        u_null = np.where(u_null >= 0, u_null ** (1.0 / n), np.nan)
    ax.plot(u, v_null, lw=2.4, label="dv/dt=0")
    ax.plot(u, u_null, lw=2.4, label="du/dt=0")
    if n == 1:
        pts = [(1.7913, 1.7913, "stable")]
    else:
        pts = [(0.2087, 4.7913, "stable"), (1.5160, 1.5160, "unstable"),
               (4.7913, 0.2087, "stable")]
    for x, y, kind in pts:
        color = "#1f9d55" if kind == "stable" else "#d9480f"
        ax.scatter([x], [y], s=90, color=color, zorder=5, edgecolor="white", lw=1.2)
        ax.annotate(kind, (x, y), textcoords="offset points", xytext=(8, 8), fontsize=9,
                    color=color)
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 6)
    ax.set_xlabel("u（抑制因子 A）")
    ax.set_ylabel("v（抑制因子 B）")
    ax.set_title("n = %d  →  %s" % (n, "单稳态" if n == 1 else "双稳态"))
    ax.grid(alpha=0.25)
    ax.legend(loc="upper right", fontsize=8)

fig.suptitle("互相抑制的两个基因：相图上的不动点（α=5）", fontsize=13)
fig.tight_layout()
out = "/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261114/438/chart-3.png"
fig.savefig(out, bbox_inches="tight")
print("saved", out)
