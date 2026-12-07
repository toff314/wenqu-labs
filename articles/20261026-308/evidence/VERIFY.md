# VERIFY：andrej-karpathy-skills 的一手验证

验证时间：2026-10-27（Asia/Shanghai）
仓库 HEAD：`2c606141936f1eeef17fa3043a72095b4765b9c2`
环境：见 `env.txt`（Python 3.12.12、gh 2.93.0、tiktoken 0.14.0、Linux x86_64）

## 问题（我们想验证什么）

1. 这个仓库真的只有“一个 CLAUDE.md 文件”吗？核心 payload 到底占多少？
2. 四原则正文是否真的在多份分发目标里重复？重复是否靠人工同步？
3. README 宣称 MIT，仓库是否真的有许可证？安装命令与仓库身份是否一致？
4. 22 万星在同业里处于什么位置？star 与仓库体积、fork、PR 治理是什么关系？

## 代码（可复现脚本）

| 编号 | 脚本 | 作用 |
|---|---|---|
| v01 | `v01-repo-audit/run.py` | 文件清单、核心 payload、三份拷贝哈希、LICENSE、GitHub 计数器、README 安装引用 |
| v02 | `v02-packaging-audit/run.py` | plugin/marketplace/SKILL/Cursor 清单解析、路径存在性、安装 URL 可达性 |
| v03 | `v03-peer-benchmark/run.py` | 五个同类仓库的 stars/forks/size/star-per-KB 对比 |

运行命令：

```bash
python3 v01-repo-audit/run.py
python3 v02-packaging-audit/run.py
python3 v03-peer-benchmark/run.py
```

## 输出（关键行，完整输出见各目录 out.log）

### v01：文件与重复

```text
file_count=9 total_text_bytes=37694
CLAUDE.md bytes=2357 lines=65 cl100k_tokens=532
payload_share_of_text=6.253%
CLAUDE.md: bytes=1935 sha256=8b113fe6ecbc18df
skills/karpathy-guidelines/SKILL.md: bytes=1935 sha256=8b113fe6ecbc18df
.cursor/rules/karpathy-guidelines.mdc: bytes=1935 sha256=8b113fe6ecbc18df
unique_core_variants=1 (1 means byte-identical core)
core_block_bytes=1935 duplicated_core_bytes=5805
three_targets_total_bytes=7513
```

### v01：许可证与计数器

```text
license_files=NONE
README_mentions_MIT=True
github_api_license=None
stargazers_count=224322
forks_count=22449
subscribers_count=1288
commits_on_main_sampled=28
pr_total=169 open=109 closed=48 merged=12
has_issues=False
readme_owner_refs=['forrestchang']
actual_owner=multica-ai
```

### v02：包装清单

```text
plugin.name=andrej-karpathy-skills
plugin.version=1.0.0
plugin.license=MIT
plugin.skills=['./skills/karpathy-guidelines']
  path './skills/karpathy-guidelines' exists=True has_SKILL_md=True
marketplace.name=karpathy-skills
marketplace.plugins=['andrej-karpathy-skills']
old_org_raw_CLAUDE=200
new_org_raw_CLAUDE=200
old_org_repo=200
new_org_repo=200
```

### v03：同业对比

```text
repo                                      stars   forks  watch       KB  star/KB   fork%   created
multica-ai/andrej-karpathy-skills        224322   22449   1288       20  11216.1   10.0%  2026-01-27
anthropics/skills                        183924   21762   1121     5731     32.1   11.8%  2025-09-22
obra/superpowers                         305462   27207   1099     7985     38.3    8.9%  2025-10-09
agentsmd/agents.md                        25128    1926    184     2131     11.8    7.7%  2025-08-19
multica-ai/multica                        53863    7076    178   175943      0.3   13.1%  2026-01-13
```

## 结论（每条断言与不成立的条件）

| 断言 | 方法 | 输出 | 结论 | 不成立的条件 |
|---|---|---|---|---|
| “一个文件”是营销简化 | 统计非 .git 文件与字节 | 9 文件 / 37,694 bytes；核心 2,357 bytes（6.25%） | 核心只是一小部分，包装/文档占 93.75% | 只计算 `CLAUDE.md` 单文件时，“一个文件”成立；讨论分发包时不成立 |
| 三份核心正文重复且靠人工同步 | 切出四原则区块做 SHA-256 | 三份均 1,935 bytes / `8b113fe6…`；`CURSOR.md` 要求手工同步 | 是同一份文本的复制，不是三次独立编写；无生成器/CI | 若未来加入生成器并提交产物，结论需更新 |
| README 的 MIT 没有落到文件 | 查找 LICENSE + GitHub API | `license_files=NONE`，API `license=None` | README 声称与法律状态不一致 | 若作者补交 LICENSE 文件，结论失效 |
| 安装路径与身份不一致但可用 | 抓 README 命令 + curl 状态码 | 命令指向 `forrestchang`；旧/新 URL 均 200 | 说明书落后于组织迁移，功能未断 | 若 README 更新为 `multica-ai`，结论失效 |
| 22 万星是“注意力密度”异常值 | 同口径 GitHub API 对比 | star/KB 11,216 vs Anthropic 32.1、superpowers 38.3 | 传播效率极高，不等于工程质量 | `size` 是 API KB，不是代码行数；不能当质量分 |
| 社区提案堆积、维护停滞 | PR 列表 + push 时间 | 169 PR / 109 open / 12 merged；最后 push 2026-04-20 | 传播是社区的，维护是作者的 | 若作者在统计后批量合并，数字会变 |

## 边界（这次验证没有证明什么）

- 没有验证“四条原则能降低错误率”。仓库本身没有 benchmark；41%→11% 是第三方 X Article 自述，未提供任务集、rubric、模型版本、重复次数。
- 没有验证“22 万星是否含假星”。只引用了 GitHub 假星研究的行业背景，没有对该仓库做假星检测，也不做指控。
- 没有验证“跨工具支持”的实际效果。只验证了 manifest/路径/URL 的存在与可达性；OpenCode 的 `AGENTS.md` 入口仍需社区 PR。
- star 快照来自不同作者/不同日期，口径不完全一致；正文图表标注“公开快照，非逐日数据”。
