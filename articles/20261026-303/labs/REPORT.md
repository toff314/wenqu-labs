# Labs 报告：BT → 奖励模型 → KL 最优策略 → DPO → 边界 → RLVR

环境：Python 3.12.12、numpy 2.4.6、scipy 1.18.1、matplotlib 3.10.9、Linux x86_64、4 cores。
所有输出由 `python3 run.py 2>&1 | tee out.log` 生成，固定随机种子；out.log 未手工编辑。
字体：WenQuanYi Micro Hei（系统字体），避免中文缺字。

---

## lab-01：Bradley–Terry 的四条可验证性质

**问题**：BT 的 `σ(z_i-z_j)` 是否真的等价于“odds 的对数 = 分数差”？它只对平移不变、对缩放敏感吗？

**代码（核心）**：
```python
def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))

for zi, zj in [(1.0, 0.0), (0.5, 0.5), (2.0, -1.0), (0.0, 3.0), (-2.0, -2.0)]:
    delta = zi - zj
    p = sigmoid(delta)
    print(f"logit(P)={np.log(p/(1-p)):.6f}  exp(delta)={np.exp(delta):.6f}")
```

**真实输出（节选）**：
```text
性质 1：logit(P) == z_i - z_j，odds == exp(z_i - z_j)
   z_i    z_j   delta    P(i>j)   logit(P)  exp(delta)
   1.0    0.0     1.0  0.731059   1.000000    2.718282
   0.5    0.5     0.0  0.500000   0.000000    1.000000
   2.0   -1.0     3.0  0.952574   3.000000   20.085537
   0.0    3.0    -3.0  0.047426  -3.000000    0.049787

性质 3：整体平移不变性（这也是 DPO 里 Z(x) 能消失的根）
c=    0.0  P(i>j)=0.869891525637  与 c=0 的差=0.000e+00
c=    5.0  P(i>j)=0.869891525637  与 c=0 的差=0.000e+00
c=  100.0  P(i>j)=0.869891525637  与 c=0 的差=6.661e-16

对照：放大分数会改变概率（BT 只对平移不变，不对缩放不变）
scale= 1.0  P(i>j)=0.86989153
scale= 2.0  P(i>j)=0.97811873
```

**结论**：BT 的概率只依赖分数差；给两个分数同加常数，概率不变。这正是 `β log Z(x)` 能在同一 prompt 的奖励差里消失的数学根。BT 不具备缩放不变性，所以 `β` 不能随便缩放。

**边界**：这是 BT 模型的性质，不是任何偏好模型都成立；当偏好数据跨 prompt 时，`Z(x)` 不同，平移不变性不再帮你。

**踩坑**：`delta=+50` 时 `sigmoid` 饱和到 1.0，`logit` 出现 `NaN/inf`；生产实现要用 `log_sigmoid`/`logsumexp`，不要先算概率再取 logit。

---

## lab-02：用偏好对学奖励函数（BT 的 MLE = 无截距逻辑回归）

**问题**：只给偏好对，能不能把真实奖励权重学回来？奖励整体加常数会怎样？每个 prompt 各带偏移会怎样？

**代码（核心）**：
```python
w_true = np.array([1.2, 0.4, -0.8])
X = phi_w - phi_l
y = (np.random.rand(n) < sigmoid(X @ w_true)).astype(float)

def fit(X, y, lr=0.5, steps=4000):
    w = np.zeros(X.shape[1])
    for _ in range(steps):
        p = sigmoid(X @ w)
        grad = X.T @ (p - y) / len(y)
        w -= lr * grad
    return w
```

**真实输出（节选）**：
```text
维度                  真实 w       学到的 w        绝对误差
helpfulness       1.2000      1.2487      0.0487
conciseness       0.4000      0.4314      0.0314
safety           -0.8000     -0.7937      0.0063

L2 误差 = 0.0583
排序准确率 = 0.7960（随机基线 0.5）

不可识别性：奖励整体加常数 c，BT 损失与准确率不变
c=    0.0  BCE=0.44154217  排序准确率=0.7957
c=  100.0  BCE=0.44154217  排序准确率=0.7957

带截距的权重 = [ 1.1977  0.4095 -0.8101  0.    ]
截距特征列恒为 0（同一 prompt 下 c_w - c_l = c - c = 0），梯度恒为 0；
```

**结论**：BT 的 MLE 就是“特征差 → 无截距逻辑回归”。它只能识别奖励的相对大小；整体加常数、每个 prompt 加偏移，都不影响损失与排序。截距特征在成对差里恒为 0，永远学不到东西。

**边界**：特征必须是可观测的、winner/loser 共享同一套特征定义；真实 LLM 的奖励模型用 LLM 隐状态做特征，不依赖手工特征。

---

## lab-03：KL 约束奖励最大化的闭式解与数值对拍

**问题**：`max E[r] - β KL` 的闭式解是否真的等于 `π_ref exp(r/β)/Z`？β 如何控制“贴近参考”与“追求奖励”的权衡？

**代码（核心）**：
```python
log_pi_star = np.log(pi_ref) + r / beta
logZ = logsumexp(log_pi_star)
pi_star = np.exp(log_pi_star - logZ)
Er = pi_star @ r
KL = np.sum(pi_star * (np.log(pi_star) - np.log(pi_ref)))
```

**真实输出（节选）**：
```text
  beta   E_pi[r]        KL       目标值J       闭式 vs 数值   sum(pi*)
   0.1    1.4968    2.1840     1.2784       2.40e-06   1.000000
   0.5    1.1058    0.8619     0.6749       2.40e-08   1.000000
   1.0    0.7056    0.2798     0.4258       5.08e-09   1.000000
  10.0    0.1891    0.0031     0.1582       3.79e-09   1.000000

pi* / (pi_ref * exp(r/beta)) = [0.25931389 ...]（8 个值完全一致）
最大值 - 最小值 = 1.11e-16（应为 0，常数即 1/Z）

beta=0.001: exp(r/beta) 最大值 = inf，是否溢出 = True，警告数 = 1
log-sum-exp 稳定计算：logZ = 1497.778092（Z 本身超出 float64 范围，但 pi* 只需 logZ）
```

**结论**：闭式解正确；β 越小越接近 argmax，β 越大越贴近 π_ref。`1/Z` 是同一个常数，8 个候选的比值完全一致。β 极小时直接 `exp(r/β)` 会溢出，必须用 log-sum-exp。

**边界**：有限候选集（K=8）；真实 LLM 的候选空间是 `vocab^T`，无法枚举，所以才需要 DPO 的“差值消元”。

---

## lab-04：Z 到底消掉了什么，以及它没消掉什么

**问题**：把 `r = β log(π*/π_ref) + β log Z` 代回 BT，Z 是否精确抵消？跨 prompt 还能不能比？

**代码（核心）**：
```python
logZ = logsumexp(np.log(pi_ref) + r / beta)
pi_star = np.exp(np.log(pi_ref) + r / beta - logZ)
r_imp = beta * (np.log(pi_star) - np.log(pi_ref))
Z_imp = np.sum(pi_ref * np.exp(r_imp / beta))
```

**真实输出（节选）**：
```text
1) 闭式解反解：r_hat 是否精确恢复原奖励
prompt 1  max|r_hat - r| = 4.441e-16
prompt 2  max|r_hat - r| = 0.000e+00

2) 隐式奖励 = 真奖励 - beta*logZ(x)（prompt 级常数）
prompt 1  logZ = 3.984548   beta*logZ = 1.992274
prompt 1  r - r_imp 的极差 = 6.661e-16

3) 同一 prompt 内，两两偏好概率完全一致
prompt 1 所有 56 个有序对的 |P_true - P_imp| 最大值 = 2.220e-16

4) 隐式奖励自己的配分函数恒等于 1
prompt 1  Z_imp = sum_y pi_ref(y) exp(r_imp(y)/beta) = 1.000000000000

5) 跨 prompt 比较：排序会翻车
prompt 1 输出 #1: 真实 r=1.50, 隐式 r_imp=-0.4923
prompt 2 输出 #0: 真实 r=1.00, 隐式 r_imp=0.0000
真实排序：prompt1 #1 (1.50) > prompt2 #0 (1.00)
隐式排序：prompt1 #1 (-0.4923) < prompt2 #0 (0.0000)  ← 翻转
跨 prompt 输出对的排序不一致率 = 8/92 = 0.0870
```

**结论**：同一 prompt 内，Z 精确抵消（误差 1e-16）；隐式奖励等于真奖励减一个 prompt 级常数；它自己的配分函数恒为 1（DPO 选的那个规范）。跨 prompt 比较时，各自的 `β log Z(x)` 不同，排序会翻车（本实验 8.7% 不一致）。

**边界**：跨 prompt 的不一致率取决于两个 prompt 的 `Z` 差距；不是“必然 8.7%”，而是“没有跨 prompt 可比性保证”。

---

## lab-05：DPO 损失的梯度、有限差分对拍与训练轨迹

**问题**：DPO 的梯度是否就是“提高 winner、降低 loser”，权重由 `σ(r_l-r_w)` 决定？β 如何影响 margin？

**代码（核心）**：
```python
def dpo_loss(theta, beta):
    lr = logp(theta) - logp(theta_ref)
    m = beta * (lr[w] - lr[l])
    return -np.log(sigmoid(m)), m

def dpo_grad(theta, beta):
    _, m = dpo_loss(theta, beta)
    g = np.zeros(K); g[w] = 1.0; g[l] = -1.0
    return -(1.0 - sigmoid(m)) * beta * g
```

**真实输出（节选）**：
```text
解析梯度 = [-0.24875001 -0.          0.24875001 -0.        ]
数值梯度 = [-0.24875001  0.          0.24875001 -0.        ]
最大绝对误差 = 6.21e-11
最大相对误差 = 2.50e-10

theta[0] 梯度 = -0.24875001 <- winner
theta[1] 梯度 = -0.00000000
theta[2] 梯度 = +0.24875001 <- loser
theta[3] 梯度 = -0.00000000

step       loss     margin     pi(w)     pi(l)
   0    0.69315    0.00000   0.27287   0.22341
  30    0.03386    3.36863   0.93937   0.00091

L_DPO = 0.6443966601
L_BT  = log(1+exp(-m)) = 0.6443966601
差异 = 0.00e+00
```

**结论**：DPO 梯度只动 winner 与 loser 的 logits，其他 token 梯度为 0；权重是 `1-σ(m)`。DPO loss 与把隐式奖励差塞进 BT 的 BCE 完全相同（差 0）。

**边界**：这是 4 类候选的 toy 分类策略，不是 token-level LLM；真实 LLM 的梯度还要过 Transformer 和 softmax 的雅可比，但“提高 winner、降低 loser”的结构不变。

---

## lab-06：DPO 隐式奖励的长度偏置

**问题**：每 token 质量相同，只是回答更长，DPO margin 会不会被长度放大？长度归一化能不能消掉？

**代码（核心）**：
```python
r_imp_w = beta * ell_w * Lw
r_imp_l = beta * ell_l * Ll
margin = r_imp_w - r_imp_l
simpo_margin = beta * (ell_w - ell_l)   # 平均 log 概率，与长度无关
```

**真实输出（节选）**：
```text
   winner 长度   loser 长度   r_imp(w)   r_imp(l)    margin   DPO loss  SimPO margin
           5          5     0.0500     0.0000    0.0500    0.66846        0.0100
          10          5     0.1000     0.0000    0.1000    0.64440        0.0100
          20          5     0.2000     0.0000    0.2000    0.59814        0.0100
          50          5     0.5000     0.0000    0.5000    0.47408        0.0100

Lw=5 时 margin = 0.0500
Lw=50 时 margin = 0.5000  （是 5 token 的 10 倍）
SimPO margin 在所有长度组合下恒为 0.0100
```

**结论**：DPO 的隐式奖励是逐 token log-ratio 的和，长度是求和项数；每 token 质量相同，长度 10 倍就 margin 10 倍。SimPO 用平均 log 概率，margin 与长度无关。

**边界**：这是受控算术，不是“真实模型一定长度膨胀 10 倍”；真实数据里 winner 更长的比例、tokenizer、序列长度分布都会影响实际偏置。

---

## lab-07：SFT 的 loss mask 与 LoRA 参数账本

**问题**：SFT 是否应该在 prompt 上算 loss？LoRA 到底省多少参数？合并后是否等价？

**代码（核心）**：
```python
mask = np.array([0.0, 0.0, 1.0, 1.0])
resp_loss = (token_loss * mask).sum() / mask.sum()

for r in ranks:
    lora = r * (d + k)          # A[k,r] + B[r,d]
    ratio = lora / (d * k)

h_unmerged = x @ W + scale * (x @ A @ B)
h_merged = x @ (W + scale * (A @ B))
```

**真实输出（节选）**：
```text
全序列平均 CE        = 0.989952
response-only 平均 CE = 0.529038

rank   LoRA params     original        占比       压缩倍数
   1         8,192   16,777,216   0.049%       2048x
   8        65,536   16,777,216   0.391%        256x
  64       524,288   16,777,216   3.125%         32x

max|h_unmerged - h_merged| = 1.776e-15
W 的参数量       = 65,536
LoRA 的参数量    = 4,096
```

**结论**：SFT 只应在 response 上算 loss；分母用 mask.sum()，否则长 prompt 会稀释 loss。LoRA r=8 在 4096×4096 上只训练 0.391% 参数；`alpha/r` 缩放不能丢，合并后与未合并前向等价（误差 1.8e-15）。

**边界**：LoRA 的参数账本只算矩阵乘法的可训练参数，不含 bias/norm/embedding；实际模型还要看 target_modules 与 optimizer states。

---

## lab-08：GRPO 的组内归一化——另一个“常数消失”

**问题**：RLVR 的 GRPO 为什么不需要 critic？组内归一化对常数、全对/全错组有什么行为？

**代码（核心）**：
```python
def grpo_adv(r, eps=1e-8):
    r = np.asarray(r, dtype=float)
    return (r - r.mean()) / (r.std() + eps)
```

**真实输出（节选）**：
```text
交替   r=[1, 0, 1, 0, 1, 0, 1, 0]  mean=0.500 std=0.500
     A=[1.0, -1.0, 1.0, -1.0, 1.0, -1.0, 1.0, -1.0]
前半对 r=[1, 1, 1, 1, 0, 0, 0, 0]  mean=0.500 std=0.500
     A=[1.0, 1.0, 1.0, 1.0, -1.0, -1.0, -1.0, -1.0]
全对   std=0.000  A=[0.0, ...]  有效样本数=0
全错   std=0.000  A=[0.0, ...]  有效样本数=0

A(r)       = [1.0, -1.0, ...]
A(r + 100) = [1.0, -1.0, ...]
max|A(r) - A(r+100)| = 0.000e+00
```

**结论**：组内归一化只保留相对优势；给所有奖励加常数，优势不变；全对/全错组没有信号，需要动态采样过滤。这和 BT 的“只差可识别”是同一种“常数消元”思想，但目的不同：BT 是为了建模偏好，GRPO 是为了去掉 critic。

**边界**：这是 GRPO 的优势计算 toy；真实 RLVR 还有 clipping、KL、长度惩罚、动态采样等。

---

## 复跑命令

```bash
cd labs/lab-01 && python3 run.py 2>&1 | tee out.log
# ... lab-02 ~ lab-08
```

## 结论汇总

1. BT 只识别差；平移不变，缩放敏感。
2. 奖励整体加常数/每个 prompt 加偏移，BT 损失不变；截距不可识别。
3. KL 约束最优解是 `π_ref exp(r/β)/Z`；β 控制奖励- KL 权衡。
4. 代回 BT 后，`β log Z(x)` 在同一 prompt 内精确抵消；隐式奖励的 Z=1。
5. 跨 prompt 不能直接比隐式奖励；排序会翻车。
6. DPO 梯度只推 winner/loser；损失等价于 BT 的 BCE。
7. DPO 有长度偏置；平均 log 概率（SimPO）可消掉。
8. SFT 要 mask prompt；LoRA r=8 只训练 0.391%。
9. GRPO 组内归一化也消常数；全对/全错无信号。

---

## lab-09：50 行从零实现 DPO

**问题**：把 DPO 的全部零件缩到一个 4 类 softmax 策略上，训练后隐式奖励的配分函数是否真的等于 1？

**代码（核心）**：
```python
def dpo_loss(t):
    lr = logp(t) - logp(theta_ref)
    margin = BETA * (lr[WIN] - lr[LOSE])
    return -np.log(1.0 / (1.0 + np.exp(-margin))), margin

def dpo_grad(t):
    _, margin = dpo_loss(t)
    g = np.zeros_like(t)
    g[WIN], g[LOSE] = 1.0, -1.0
    return -(1.0 - 1.0 / (1.0 + np.exp(-margin))) * BETA * g
```

**真实输出（节选）**：
```text
 step       loss     margin     pi(w)     pi(l)
    0   0.693147     0.0000  0.272872  0.223409
   40   0.025389     3.6607  0.954191  0.000517
   80   0.012653     4.3635  0.976907  0.000130
  120   0.008416     4.7735  0.984582  0.000058
  160   0.006302     5.0637  0.988433  0.000032
  200   0.005036     5.2886  0.990746  0.000021

theta        = [5.49364, -0.1, -5.29364, 0.3]
pi_final     = [0.990792, 0.003687, 2e-05, 0.005501]
r_implicit   = [0.64475, -2.002069, -4.648887, -2.002069]
Z_implicit   = 1.000000000000   （应为 1）
P(winner>loser) = 0.995002   （训练前 0.549834）
```

**结论**：DPO 训练循环里没有出现 Z；训练后隐式奖励的配分函数恒为 1；winner 概率从 0.273 升到 0.991，loser 从 0.223 降到 0.00002。

**边界**：4 类 softmax 策略不是 LLM；真实 LLM 还要处理序列 padding、label shift、EOS、bf16、分布式。
