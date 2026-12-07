# labs/REPORT.md —— 实跑证据汇总

环境见 `env.txt`（Python 3.12.12+ / Linux x86_64 / 4 核 / 2026-11-02 UTC 实测）。

## lab-01 仓库量化画像（bash + gh api）
- **问题**：这个「65 行文件」的仓库实际规模与传播速度如何？
- **命令**：`labs/lab-01/run.sh`（gh api + wc -l + python3 计算）
- **关键输出**（out.log 原文）：
  - `stars=228111 forks=22750 open_issues=138 created=2026-01-27T03:53:13Z pushed=2026-04-20T10:05:04Z license=null size_kb=20`
  - `commits=28` / `contributors=7`
  - `EXAMPLES.md / CLAUDE.md = 522/65 = 8.03x`；6 个 markdown 合计 1024 行
  - `279 天累计 228108 star -> 平均 818 star/天`（star 数随时间微涨，正文用实测值并标注时间）
- **结论**：「65 行神话」= 核心契约 65 行 + 教学示例 522 行 + 分发/文档 437 行；传播速度 ≈ 818 star/天，持续 9 个月
- **边界**：star 数为 2026-11-02 单时点快照；license=null 是 GitHub API 字段（无 LICENSE 文件）

## lab-02 反直觉发现：仓库自违反 Goal-Driven（python 正则提取）
- **问题**：EXAMPLES.md 里「❌ buggy 版」和「✅ 修复版」的 sort_scores 是否真如 PR #203 所说逐字相同？
- **命令**：`python3 labs/lab-02/run.py`
- **关键输出**（out.log 原文）：`提取到 sort_scores 函数 2 个`，两个版本的 `return sorted(scores, key=lambda x: (-x['score'], x['name']))` 完全一致，`逐字相同: True`
- **结论**：main HEAD（2c60614）上 bug 版=修复版；文中声称「Run test 10 times → fails」的测试永远不会失败。PR #203 于 2026-09-11 被关闭未合并（gh pr view 实测 mergedAt=null），issue #204 仍 open
- **边界**：结论仅针对当前 main；不排除未来合并修复

## lab-03 Goal-Driven 红→绿闭环实证（pytest）
- **问题**：「先写失败测试复现，再修复」的 loop 是否真的可机器终止？
- **命令**：`python3 labs/lab-03/run.py`（pytest 9.0.3，临时目录内 solution.py + test_sort.py）
- **关键输出**（out.log 原文）：buggy 实现 `1 failed in 0.03s exit_code=1`；修复实现 `1 passed in 0.01s exit_code=0`
- **结论**：success criteria = 「50 次运行结果唯一」，红灯→绿灯自动闭环，无需人类判断「好没好」
- **边界**：buggy 实现用 `random.shuffle` 模拟非确定性 tie 排序（CPython `sorted` 本身稳定，无法在真实 bug 语义下稳定复现 EXAMPLES.md 描述，这本身也是该示例站不住脚的原因）

## lab-04 同步契约与迁移残留验证（bash diff/grep）
- **问题**：CURSOR.md:26-28 要求的三文件同步是否成立？LICENSE 与旧 org 引用情况？
- **命令**：`bash labs/lab-04/run.sh`
- **关键输出**（out.log 原文）：
  - `CLAUDE.md vs .mdc: IDENTICAL`（原则正文逐字一致）
  - `CLAUDE.md vs SKILL.md: DIFFER` —— SKILL.md 缺尾部 3 行（空行+分隔线+成功度量 footer），同步契约部分失效
  - `根目录无 LICENSE 文件` + plugin.json:8 `"license": "MIT"`（声称与事实不符）
  - README.md 3 处仍指向旧 org：`forrestchang/andrej-karpathy-skills`（105/119/125 行）
- **结论**：多通道分发的「同一契约」在 Cursor 通道成立、SKILL.md 通道缺 footer；组织迁移（forrestchang→multica-ai）后安装命令引用未更新（GitHub 自动重定向所以仍可用）
- **边界**：diff 基于 `## 1. Think Before Coding` 到文件尾的抽取；frontmatter 不参与比较
