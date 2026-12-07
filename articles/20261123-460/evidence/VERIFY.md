# VERIFY.md —— 一手验证断言清单

环境：见 env.txt（python3 / git 版本、UTC 时间、EGM HEAD 70406c4）。

## 断言 1：EGM 的反谄媚约束块在公开仓库中从第一天就存在，且措辞跨技能逐字一致

- 方法：`evidence/v02-git-archaeology/run.sh`（git log -S 考古）+ `evidence/v01-constraint-census/run.sh`（跨文件措辞比较）
- 关键输出：
  - `git log -S "No Glazing"` 最早命中 `096e9ad 2026-10-21 Brian Suchy feat: initial open-source release of Elephant-Goldfish Model (EGM)`——约束块随首次公开提交进入仓库（v02 out.log 第 1-8 节）。
  - egm-brainstorm 与 egm-review 的 "Default to Stress-Testing" 条目在剥离条目编号后 `RESULT: identical wording across skills`（v01 out.log 第 57-60 行）。
- 结论：成立。约束不是社区后期补丁，而是内部积累的一部分。
- 不成立的条件：克隆仓库历史被截断（公开历史自 10-21 开始，建仓前的内部历史不可见）。

## 断言 2："每个技能都有同一组约束"在字面上不成立 —— 逐字一致的是核心三技能

- 方法：v01 out.log 第 3 节，对 8 个技能目录逐一检查 6 条核心约束精确措辞。
- 关键输出：
  - `egm-brainstorm / egm-draft / egm-review: ALL 6 core constraints present (verbatim)`
  - egm-bootstrap、egm-drift-report、egm-resolve、egm-review-loop：6 条全部缺失；egm-lite：措辞变体（"Non-Sycophantic Posture"，v01 第 3c 节）。
- 结论：用户主题中的"每个技能"应理解为"每个面向对话/评审的技能"；严格字面成立的是 3/8，概念级覆盖 4/8。
- 文章处理：正文如实写"八个技能里三个逐字、一个改写"，并把它解读为工程取舍而非疏漏。

## 断言 3：约束短语在仓库中的分布高度集中

- 方法：v01 out.log 第 1 节，8 个约束短语各命中 3 个文件、各出现 3 次（skills/egm-brainstorm|draft|review/SKILL.md）。
- agents/ 目录 10 个评审人格文件 0/6 携带该组约束（v01 第 4 节）——反谄媚约束只作用于"会跟用户对话"的技能层，评审子代理靠"零上下文+敌对姿态"的另一套机制约束。
- 结论：成立。

## 断言 4（外部事实，一手来源见 research.md）

- OpenAI 2025-04-29 回滚公告、2025-05-02 复盘：openai.com 原文，含时间线与机制解释。
- Perez et al. 2022 / Sharma et al. 2023：arXiv 原文摘要。
- EGM 仓库 22,275 stars / 1,641 forks / 164 open issues：GitHub API 2026-11-23 实时返回。
- HN 讨论引语：hn.algolia.com API 原文。
