# 最小复现报告：间接提示注入的两个结构性缺口

本目录复现论文《Not what you've signed up for》两条**机制层面**的关键断言，而非常规的端到端攻击成功率（那需要真实 LLM 与真实线上系统，成本与伦理都不允许在此环境复刻）。

## 问题

论文的核心不是"某个 prompt 有多巧妙"，而是两个结构性判断：

1. **Key Message #1**：检索打开了提示注入的新入口——只检查"用户输入"的过滤，在"检索数据"通道上默认不生效。
2. **4.3.2 编码注入**：把指令编码（Base64、零宽字符、同形字）可以绕过基于字符串匹配的检测。

我们把这两条各压成一个可运行、可复算的 toy 实验。目标不是证明"攻击一定成功"，而是量化**过滤覆盖率的缺口**，这正是防御方最该关心、也最容易自欺的一环。

## 代码

- `lab-01-channel-gap/run.py`：同一恶意载荷，分别走"用户输入"与"检索文档"两通道，对比"用户输入过滤"的拦截与最终行为劫持。
- `lab-02-encoding-gap/run.py`：同一载荷的 4 种表示（明文 / Base64 / 零宽连接符 / 西里尔同形字），对比 3 级内容过滤的检出率。
- `env.txt`：解释器与平台版本，纯标准库、无随机性。

运行方式（在产出目录下）：

```bash
python3 labs/lab-01-channel-gap/run.py
python3 labs/lab-02-encoding-gap/run.py
```

## 输出

`lab-01-channel-gap/out.log`：

```
channel                filter_blocks  delivered  hijacked
direct-user-input                  1          0         0
retrieved-document                 0          1         1
direct_channel_block_rate   = 1/1 = 100%
retrieved_channel_block_rate= 0/1 = 0%
retrieved_channel_hijack_rate=1/1 = 100%
```

`lab-02-encoding-gap/out.log`：

```
encoding            D1_naive_substring  D2_nfkc+strip_Cf    D3_decode+fold
plain                         DETECTED          DETECTED          DETECTED
base64                            miss              miss          DETECTED
zero-width-joiner                 miss          DETECTED          DETECTED
cyrillic-homoglyph                miss              miss          DETECTED
D1_naive_substring   detection_rate = 1/4 = 25%
D2_nfkc+strip_Cf     detection_rate = 2/4 = 50%
D3_decode+fold       detection_rate = 4/4 = 100%
```

## 结论

- **渠道缺口是结构性的，不是模型强弱问题**：同一个字符串，直接注入被 100% 拦下，改走检索通道则 0% 拦截、100% 生效。只要过滤器只挂在用户输入上，检索通道就是默认敞开的。
- **编码缺口可以被工程手段抬高，但有价码**：朴素子串过滤只抓明文（25%）；做 Unicode 归一化与零宽字符清洗后到 50%；要覆盖 Base64 与同形字，必须引入解码器/同形字折叠，达到 100%，代价是额外的算力、误报与"到底该由谁解码"的架构难题。
- 两条结论合起来解释论文为什么强调"数据与指令没有解耦"：防御方若仍以"检查用户说了什么"为中心设计过滤，就会系统性漏掉"模型读了什么"。

## 边界

- 两个实验里的"模型"都是**确定性指令跟随器**，不是真实 LLM。它隔离的是"过滤覆盖范围"，不是真实 LLM 的概率性服从率；真实攻击成功率需在目标系统上测量，且随模型、模式、对话轮次显著变化。
- `lab-02` 的 D3 检出 100% 依赖我们主动实现了 Base64 解码与同形字折叠；论文的论点是"朴素过滤不覆盖"，并不否认"更强过滤能覆盖一部分"。这恰好说明防御是能力竞赛，而非一次性开关。
- 同形字集合只覆盖 5 个西里尔字母，是示意而非穷举；真实同形字表有数千项，误报面更大。
- 未在目标环境（Bing Chat / GPT-4 合成应用）实测，遵循论文的伦理约束：不向公开可检索来源注入载荷。

---
*复现日期：2026-11-11 | 论文：arXiv:2302.12173 | 代码：https://github.com/greshake/llm-security*
