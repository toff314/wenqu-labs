# A2.5 一手验证记录（人体编程）

环境：Python 3.12.12，numpy 2.4.6，scipy 1.18.1，matplotlib 3.10.9，Linux，2026-11-14 CST。
所有脚本在 `evidence/v0X-*/run.py`，输出在 `out.log`，可原样复跑。

## v01 基因双稳态开关：互斥抑制≠双稳态

- 断言：两个转录抑制因子互相抑制，并不自动等于“双稳态存储单元”；需要 Hill 系数 n > 1 的协同性。
- 方法：解 ODE `du/dt = α/(1+v^n) - u`，`dv/dt = α/(1+u^n) - v`，α=5；对 n=1..4 网格扫描不动点并做雅可比特征值判稳。
- 真实输出（节选）：

```text
n=1 fixed point (u=1.7913, v=1.7913) STABLE eig=[-0.358 -1.642]
  -> stable fixed points: 1  MONOSTABLE
n=2 fixed point (u=0.2087, v=4.7913) STABLE eig=[-0.6 -1.4]
n=2 fixed point (u=1.5160, v=1.5160) unstable eig=[ 0.394 -2.394]
n=2 fixed point (u=4.7913, v=0.2087) STABLE eig=[-0.6 -1.4]
  -> stable fixed points: 2  BISTABLE
n=3 fixed point (u=0.0397, v=4.9997) STABLE eig=[-0.976 -1.024]
n=3 fixed point (u=1.3794, v=1.3794) unstable eig=[ 1.172 -3.172]
n=3 fixed point (u=4.9997, v=0.0397) STABLE eig=[-0.976 -1.024]
  -> stable fixed points: 2  BISTABLE
```

- 结论：n=1 时只有一个稳定态，写不进去“0/1”；n≥2 才出现两个稳定态。**这是必须跑方程才能得出的结论**，靠直觉会说“互相抑制=开关”。
- 不成立的条件：引入额外正反馈、降解速率不对称、或 α 极小时，阈值会移动。

## v02 DNA 信息密度

- 断言：DNA 的理论信息密度远高于现有存储介质，但“写”的成本与“读”完全不对称。
- 真实输出：

```text
haploid  : 3099734149 bp -> 6199468298 bits -> 739.03 MB
diploid  : 6199468298 bp -> 12398936596 bits -> 1.44 GB
diploid, naive 1 byte/base (FASTQ text-ish): 5.77 GB
physical: ~6.6 pg DNA per diploid cell
theoretical density: 1.879e+21 bits/g = 234.8 EB/g
synthesizing one haploid genome copy at $1e-04/bp = $309973
synthesizing one haploid genome copy at $2e-05/bp = $61995
  bytes per dollar: 5000.0 / 25000.0
```

- 结论：一个二倍体人基因组的信息量约 1.44 GB（理想 2 bit/bp），但按 2024 年前后约 $2e-5–1e-4/bp 的合成报价，从头写一遍需 6.2–31 万美元（按单倍体 31 亿 bp 计）。**读得起的分子，写不起。**
- 不成立的条件：合成价格继续按 Carlson 曲线下降、或使用纠错编码后有效信息密度下降。

## v03 群体规模下的脱靶计数

- 断言：“脱靶率 1e-5”在细胞治疗规模上不是小数，而是百万级细胞。
- 方法：解析期望 + 小规模 Monte Carlo（20 万细胞，3 次，seed=42）交叉验证。
- 真实输出：

```text
1e11 cells, p_on=0.90, p_off=1e-5
  expected on-target cells : 9.000e+10
  expected off-target cells: 1.000e+06
1e11 cells, p_on=0.90, p_off=1e-7
  expected off-target cells: 1.000e+04
Monte Carlo (200k cells, 0.90, 1e-5), mean over 3 trials:
  on-target  = 180006 (analytic 180000)
  off-target = 2.3 (analytic 2.0)
```

- 结论：把 1e-5 的脱靶率放到 1e11 个细胞上，期望 100 万个细胞带非预期编辑；即使降到 1e-7，也有 1 万个。
- 不成立的条件：脱靶并非独立同分布（存在热点、克隆扩增），实际分布比泊松更厚尾，此处只是下界量级。
