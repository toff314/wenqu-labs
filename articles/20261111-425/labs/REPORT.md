# labs/REPORT.md — 最小复现报告

论文：A Programming Paradigm for Spatiotemporal Composability（arXiv:2608.25512）

本目录只复现**机制层面的关键断言**，不复现论文的数值结果（论文本身没有性能数字，
见 scorecard 的「实验完备性」扣分）。两个 lab 都是纯标准库 Python、无随机、顺序固定。

---

## lab-01：可逆效应与独立性

**问题（断言）**
- 定理 16：效应序列按应用的反序回退，必然精确回到初始状态。
- 定理 43：两两独立的效应，其逆按**任意置换**回退都回到初始状态。
- 反例对照：同一键上的"后写覆盖"不独立，任意置换应失败、LIFO 应成功。

**代码**：`lab-01/run.py`。效应形式严格按原文 Def 8：`e : Γ → Γ × (Γ → Γ)`，
逆在应用点返回（这是论文相对经典 `track(f,g)` 的关键改动）。

**输出**（`lab-01/out.log`，逐字）：

```
=== lab-01: reversible effects / independence ===
[A] distinct keys, 6 effects     : 720/720 permutations recover
[B] same key + unique tags (6)   : 720/720 permutations recover
[C] same key, last-writer-wins(4): 6/24 permutations recover; strict LIFO recovers = True
[D] interleaved A/B, 6 effects   : 720/720 permutations recover
    first failing permutation (C): (0, 1, 2, 3) -> {'cfg': 'v2'}
elapsed = 0.0076s
exit = 0
exit=0
```

**结论**
- [A][D] 支持定理 43：不同键（以及交错的两个组件）在 720 种逆序下全部恢复，
  说明"卸载顺序自由"不是纸面结论。
- [B] 是论文 §3.4.2 那个关键分界的实证：**同一个键**只要每次注册带唯一标识，
  仍然可交换（720/720）；所以"同键 = 冲突"是错的，关键是操作是否命名了唯一对象。
- [C] 给出反面：后写覆盖的逆携带"应用点旧值"，24 种置换只有 6 种正确，
  严格 LIFO 才必定正确——这解释了为什么论文的累加器必须按 LIFO 复合，
  而跨组件的顺序自由必须靠独立性另行争取。

**边界（什么不成立）**
- 这里用的是 Python dict，不是论文的 `≃` 观察等价；只验证"相等"这一最细的特例。
- 没有测"逆写错"的情形：原论文的见证由作者手写、运行时不检查（§5.1.1 明说），
  本 lab 也默认逆是对的。这恰恰是该范式最大的工程风险，见正文批判性追问 Q1。
- 置换穷举是 O(n!)，n=6 时 720 次；n=10 就是 362 万次，不能直接外推到 4000 插件规模。

---

## lab-02：反应式余效应与生命周期顺序

**问题（断言）**
- Def 22：上下文变化按组件规约分为激活 / 停用 / 中性，只有受影响的组件被重载。
- 定理 70：提供者的撤回晚于所有消费者停用；已提交视图在组件存活期间不变。
- 对照：粗粒度"重启全部"（论文 §1.2.3 批评的方案）会重载全部组件、丢失全部组件内状态。

**代码**：`lab-02/run.py`。12 个组件、3 个提供者；每次替换提供者时，
先停用依赖者 → 卸载旧提供者 → 装载新提供者 → 重新激活依赖者。

**输出**（`lab-02/out.log`，逐字）：

```
=== lab-02: reactive coeffect lifecycle ===
initial activation: reloads=12 state_lost=0
swap db x10      : reactive reloads=40 (4 consumers x10) state_lost=40 | restart-all reloads=120 state_lost=120
neutral change   : reactive reloads=0 state_lost=0 | restart-all reloads=12 state_lost=12
event order (one swap):
  deactivate store-user -> deactivate auth -> deactivate stats -> deactivate search-index -> unload provider db#v10 -> load provider db#v11 -> activate store-user -> activate auth -> activate stats -> activate search-index
elapsed = 0.0002s
exit = 0
exit=0
```

**结论**
- 10 次换库：反应式 40 次重载 / 40 次状态丢失；全量重启 120 / 120。
  比例是 3:1，但真正重要的不是这个数字，而是**哪些组件没被动到**：
  8 个不依赖 db 的组件（msg-router、scheduler、metrics……）一次都没停，
  这正是论文"局部性"的含义。
- 中性变更（没人声明的键）触发 0 次重载，而全量重启仍要 12 次——这是
  "按规约分类"相对"按事件广播"的差别。
- 事件顺序直接对上定理 70：4 个消费者全部 `deactivate` 之后，才出现
  `unload provider`；新提供者 `load` 之后才重新 `activate`。

**边界（什么不成立）**
- 这是**机制模拟**，不是 Cordis 的压测：没有真实异步、没有 Proxy 访问开销、
  没有 `notify` 的全纤维遍历成本。因此它**不能**用来论证性能，
  只能用来检查顺序与分类逻辑。
- state_lost 的定义偏严：论文允许把状态放进生命周期更长的依赖键里从而存活
  （§6.1/§7.3），本 lab 没有建这个逃生通道，所以 40 是上界。
- 没有覆盖失败路径（§4.4 的 FAILED 状态）、也没有覆盖循环依赖（§6.5）。

---

## 复现方式

```
cd labs/lab-01 && python3 run.py   # 约 0.01s
cd labs/lab-02 && python3 run.py   # < 0.01s
```

环境见 `labs/env.txt`。
