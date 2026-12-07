# labs/REPORT.md — Kimi Skills 两次快照分析

环境：Python 3.12.12+ / Linux VM-0-8-opencloudos 6.6.92 / git 2.x / 跑测时间 2026-10-30T03:17-03:20Z（见 env.txt）

## lab-01 快照 diff 与领域分类（run.py，exit 0）
- 问题：两次快照（023fbf9 vs HEAD）目录级 diff 与领域迁移？
- 输出：out.log。结论：231→276（+48/−3）；写作+7、设计+6 为增量主力；kimi- 前缀 3→6。
- 边界：领域分类基于目录名关键词规则，存在个别误分（如 astro-observation-report 归入开发类）；「其他」类 11 个为规则未覆盖词。

## lab-02 卫生与规模指标（run.py，exit 0）
- 问题：文件规模、node_modules、frontmatter 字段、description 长度？
- 输出：out.log。结论：文件 5387→2504；node_modules 239→0；license 覆盖 161/370；description p50=215 字符。
- 边界：description 多行 YAML 块的正则解析可能漏解析少量非常规格式（n=365 vs SKILL.md 366）。

## lab-03 近似重复检测（run.py，exit 0）
- 问题：276 个技能中存在哪些近似重复对？
- 输出：out.log。结论：4 对（deep-research/v2 完全相同 Jaccard=1.00 等），详见正文 6.1/6.2。
- 边界：阈值 0.45 为经验值，低于阈值的弱相似对不报告；中英文混合 token 会被切分降低 Jaccard。

## lab-04 提交时间线（run.sh，exit 0）
- 问题：提交者/日期分布与「清洗日」模式？
- 输出：out.log。结论：05-14 单日 7 提交；165 天休眠；作者 5 个（袁兀 10、Kimi Agent 5、toff314 3、Kimi 1、agent 1）。
- 边界：本仓库为用户侧抓取仓库，时间线反映抓取与整理节奏，不等于厂商侧更新节奏（正文第三章已声明）。
