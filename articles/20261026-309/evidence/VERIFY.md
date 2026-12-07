# VERIFY — DeepInfer article

环境：见 `env.txt`（Python 3.12.12，Linux x86_64，**无 torch、无 CUDA、无 SM100/Ascend 950**）。

因此本文不声称任何“端到端推理实测”。所有性能数字来自官方文档/图表或第三方测量，并标注口径。这里的三组实验是把源码里的**机制**抽出来跑一遍，用于验证逻辑与边界，不是 DeepInfer 的 benchmark。

---

## V01 — EPLB 贪心：token 均衡 ≠ 时间均衡

- **断言**：`policy.py` 的贪心目标能降低“每步最慢 rank 的负载”；但当某张卡更慢时，只用 token 数做均衡会把慢卡隐藏掉。
- **方法**：由于环境无 torch，按 `deepinfer/model_executor/eplb/policy.py` 的**单层、无跨层共享**目标，用纯 Python 复现：32 个 logical expert、8 个冗余副本、5 个 rank、10 个历史 step，Zipf 热度 + 固定种子噪声；先贪心分配副本，再 batch-greedy 放置；然后给 rank 2 设 0.65× 速度，比较 token-balanced 与 time-aware 放置。
- **命令**：
  ```bash
  cd evidence/v01-eplb && python3 run.py
  ```
- **输出**：见 `v01-eplb/out.log`。关键行：
  ```text
  deterministic: True
  initial   : sum_of_step_max=1191055.0
  rebalanced: sum_of_step_max=722756.667
  sum_of_step_max improvement: 39.32%
  slow-rank id=2 speed=0.65
  token-balanced (time): sum_of_step_max=1029872.051
  time-aware     (time): sum_of_step_max=785924.526
  slow-rank penalty recovery: 23.69%
  ```
- **结论**：在合成分布上，EPLB 目标把“每步最大 rank 负载之和”降了约 39%；但如果 rank 2 只有 0.65× 速度，token 均衡的放置按时间算会多出约 23.7% 的最大步耗时。**token 均衡指标本身看不见慢卡**；要补这个洞，需要 per-rank step time 反馈，而不是只改权重。
- **不成立的条件**：这是单层、合成数据、已知速度的复现；真实 EPLB 是多层、动态窗口、带通信/显存约束的。数字不能外推为 DeepInfer 的实际收益。

---

## V02 — ZOS：气泡能被藏住，但有上限

- **断言**：把 CPU 的 post-process / schedule 叠到 GPU forward/sample 后面，可以消除 GPU 空闲；但当 CPU 工作超过 GPU 工作时间，气泡会回来。
- **方法**：离散事件模型，假设 forward=8 ms、sample=1 ms、post=2 ms、schedule=1 ms；对比同步与流水线，并扫描 CPU 工作 1–12 ms。
- **命令**：
  ```bash
  cd evidence/v02-zos && python3 run.py
  ```
- **输出**：见 `v02-zos/out.log`。关键行：
  ```text
  synchronous: cpu_work=3.0ms cycle=12.0ms gpu_util=75.0% idle=3.0ms
  pipelined  : cpu_work=3.0ms cycle=9.0ms gpu_util=100.0% idle=0.0ms
  cpu_work=9  pipeline_util=100.0%  idle=0.0
  cpu_work=10 pipeline_util=90.0%   idle=1.0
  ```
- **结论**：在假设参数下，post+schedule 只要不超过 9 ms，GPU 就能吃满；超过 9 ms，空闲重新出现。ZOS 不是“无限加速”，它把瓶颈从 GPU 空闲转移到了 CPU 工作时长。
- **不成立的条件**：参数是假设值；真实 step 时间受 batch、context、kernel、通信影响。该实验只验证机制，不验证 DeepInfer 的实际利用率。

---

## V03 — LCFS：最短输出先调度，最长输出先被抢占

- **断言**：`scheduler.hpp` 的 LCFS 代码等价于“按 output_len 降序排，从尾部调度，KV 不足时从头部抢占”。
- **方法**：用同样的 comparator 和双指针循环，对 10 条 output_len 为 5–120 的序列、容量 6 的玩具场景跑一遍。
- **命令**：
  ```bash
  cd evidence/v03-lcfs && python3 run.py
  ```
- **输出**：见 `v03-lcfs/out.log`。关键行：
  ```text
  scheduled (shortest first): ['s0', 's1', 's2', 's3', 's4', 's5']
  preempted (longest first): ['s9', 's8', 's7', 's6']
  scheduled output lens: [5, 8, 12, 20, 30, 42]
  ```
- **结论**：代码行为与注释一致：短请求优先，长请求先被抢占。这是交互延迟/吞吐的折中，不是公平调度。
- **不成立的条件**：玩具场景没有真实 KV block 分配、抢占重算、结构化输出等状态；只验证排序与抢占顺序。

---

## 口径

- 本文没有 `[实测]` 标签；所有实验标为 `[实验]`，并明确“机制复现，不是端到端 benchmark”。
- 官方数字标注为“官方自报”；vLLM 数字标注为“vLLM 团队自报”；图表读数标注“按图读数近似”。
