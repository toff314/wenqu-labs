# labs/REPORT.md — 实跑证据汇总

环境：见 labs/env.txt（Python 3.12.12+ / SQLite 3.42.0 / 4 核 x86_64 / 2026-11-02 UTC）。

## lab-01：工具发现的 AST 预扫描实测
- **问题**：registry.py 注释称 AST 扫描 ~145ms over ~100 文件；注册点 44-53 个等数字是否属实？
- **代码**：`labs/lab-01/run.py`（复刻 `_module_registers_tools` 判定逻辑，对 `src/tools/*.py` 288 个文件做 AST 解析）
- **真实输出**（out.log 摘要）：注册文件 45 个；`registry.register()` 静态调用点 52 个；扫描耗时 **1067-1241ms / 288 文件**；kanban 表驱动注册 15 个；TOOLSETS 59 个；HARDLINE 12 / DANGEROUS 110。六项自检全 PASS。
- **结论**：数字方向全部证实；两处与早前调研报告的微小差异（44→45、53→52）来自仓库日更漂移，以当日克隆为准。扫描耗时与 "~145ms/~100 文件" 同数量级（本机 288 文件约 1.1s，含完整 AST 解析）。
- **边界**：仅扫描 `tools/*.py`；`tools/<pkg>/tool.py` 另有 2 个注册文件（grep 补测 46 文件/56 行含跨行调用）。

## lab-02：危险命令审批检测实测（真实源码 import）
- **问题**：HARDLINE 12 条"永不可绕过"与 DANGEROUS 110 条能否拦住真实攻击变体？
- **代码**：`labs/lab-02/run.py`（`sys.path` 指向克隆源码后 `from tools.approval_detection import ...`，该模块纯标准库）
- **真实输出**（out.log）：11 个用例全部正确分类——`rm -rf /`、`rm -rf --no-preserve-root /`、`rm / -rf`（GNU permute 参数后置变体）、`rm -fr $HOME` 判 hardline；`iwr|iex`、`powershell -enc`、写 `~/.ssh/authorized_keys`、写 `~/.hermes/.env` 判 dangerous；`cat /etc/os-release` 等 3 条良性命令判 clean。误判 0/11 PASS。
- **结论**：反直觉变体（`rm / -rf` 参数后置）确实被拦截，与源码注释"移植 openai/codex#33464"一致。
- **边界**：仅测静态检测层；审批流（人类确认/guardian LLM/熔断器）需完整 hermes 环境。

## lab-03：FTS5 中文检索三索引动机实测
- **问题**：源码注释称 trigram 要求查询词 ≥3 字符，1-2 字中文词会 fall through 到 LIKE 全表扫描（多 GB 安装实测 3-6s CPU）。属实吗？
- **代码**：`labs/lab-03/run.py`（内存 SQLite，unicode61 与 trigram 两张 FTS5 表，4000 条合成中文消息）
- **真实输出**（out.log）：
  - 两字词「项目」：unicode61 MATCH **命中 0 行**（默认 tokenizer 对未分词中文查询失效），trigram MATCH **命中 0 行**（<3 字符限制证实），LIKE 命中 2400 行（唯一正确路径，3.25ms）
  - 四字短语「项目会议」：trigram MATCH 命中 800 行（索引生效），unicode61 仍 0 行
  - 性能对比：trigram 索引 0.39ms vs LIKE 全表扫描 3.48ms，**9.0 倍差距**；结果集一致性 PASS
- **结论**：源码注释的动机成立——默认 tokenizer 对中文查询不可靠，两字词只有全表扫描一条路；LIKE 比索引慢约一个数量级且随数据量线性恶化，放大到多 GB 语料即对应注释中的 3-6s。
- **边界**：unicode61 命中 0 的内部 tokenizer 原因未深究（本 SQLite 3.42.0 环境实测行为）；合成语料 53 万字符，非多 GB 级。
