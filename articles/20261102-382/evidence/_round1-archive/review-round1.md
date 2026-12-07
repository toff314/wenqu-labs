# 审核报告：26.8 万 star、0 个正式版：DeepSeek Harness 把"内核"也做成了插件

## 基本信息
- 字数：10,090 汉字（不含代码块/表格，脚本统计）
- 图表数：3 张文件（cover.jpeg + chart-1.png + chart-2.png），正文引用仅 2 处
- 表格数：4 个
- 审核时间：2026-11-02T03:59Z（round 1）

## 硬性检查
- [x] scan_padding PASS（标记 2 段 < 阈值 3）
- [x] scan_cliche PASS（违禁词 0）
- [ ] **图片引用：chart-1/chart-2 双向命中、无绝对路径，但 cover.jpeg 未被正文引用**（A4 硬项：所有生成的图片必须有 Markdown 引用）
- [x] check_writer_claims：脚本 0 claims 命中（writer_notes 无可机判断言格式），人工核验主要自陈（字数/图片 2 处/章节齐全）属实
- [x] verify-mermaid PASS（0 代码块，本任务未要求 Mermaid，writer 已声明）
- [ ] **check_labs.py --min-labs 2：FAIL（F5）**——F5 命中实为 writer_notes.md:57 在自陈中字面引用禁语「"见 evidence/"、"详见 VERIFY.md"」所致，正文本身干净；改写 notes 重跑即可过。W3 warn：v02 out.log 无 exit code/耗时
- [x] front matter 泄漏检查 PASS（无 `---`/`task_id:`/「见 evidence」/「详见 VERIFY」）
- [x] 字数 10,090 ≥ 10,000
- [ ] **证据可追溯：正文「137.6 万行 / 538,933 行」与 evidence/v02 out.log（1,179,294 / 468,918）不一致**（VERIFY.md 断言 4 称方法输出见 out.log，但 out.log 无此二数）

## 语义核验记录（抽样）

**[实测] 断言（抽 8 条，全部命中）**：
1. node v22.22.0 / npm 10.9.4 → v01 out.log:2-4 ✓
2. added 618 packages in 4m / install exit=0 → v01 out.log:43-44 ✓
3. Node 22 运行 0.2.1-rc.5 / run exit=0 → v01 out.log:45-47 ✓
4. npx 撞名 legacy 包打出 10.2.2 → v01 out.log:18-20 ✓
5. headless dump 98 个 `- id:` 行 / 全文 382 行 → headless-dump-full.txt 实测 grep -c = 98、wc -l = 382 ✓
6. 默认 provider deepseek-official / model deepseek-flash → v01 out.log:101-105 ✓
7. star 采样 4,782 / 42,181 / 86,359 / 156,732 / 205,752 / 263,347 → wayback-stars.json 16 点逐值比对 ✓
8. 372 包 / 2,020 测试 / 32 workflows → v02 out.log:3,7,19 ✓

**[源码] 断言（抽 7 条）**：
1. tool-todo：name :22 / inject :23 / apply :118 / 全文 213 行 / JSDoc（含 "logged snapshot must equal…" 于 :73）→ 全部命中 ✓
2. shell：declare module :30-34 / ShellExecutor :64-93 / "a resolved spec from resolve, never a raw request" :88 → 全部命中 ✓
3. AGENTS.md：Registrations are effects（:133）/ waterfall MUST call next()（:136）/ per-file 100% 覆盖率门禁（:87）/ test:snapshot keyless（:90）/ vendoring policy（:185-187）/ Model-visible ⟺ logged（:137）/ capability seam 三角色（:140）→ 全部命中 ✓
4. postmortem 0001：178 green tests、100% line coverage、Zed 连接触崩、"cannot get property 'agents' without inject"、stray `export default apply`、Loader unwrapExports → repo/docs/postmortem/0001 命中 ✓
5. architecture.md "no privileged core" 引文逐字命中（:11）；core/agent-loop = default driver @ ctx.agentLoop（:63）；session log append-only/zstd/代际不改名（:126）；「Fork, resume, transcripts…durable settlements」引文逐字命中（:124）✓
6. allowBuilds 白名单：正文称「只有 esbuild、lefthook、node-pty、koffi 四个」→ 实际 5 个 `: true`（多一个 `@deepseek-ai/dsh-subprocess-local@file:...`，repo/pnpm-workspace.yaml:31-50，已核实）✗
7. patchedDependencies：正文称 18 个 → 实际 12 个（repo/pnpm-workspace.yaml:110-121 逐条数，已核实）✗

**数字与 research.md 一致性（抽 7 个，全部一致）**：268,539★ / 25,585 topic / 8,649 superagent-prototype / 9,525 cordis / HN 747 分 314 评论 / npm 1,705,306 & 4,840,470 / opencode 223,883 & 551 天。refresh.json 五项刷新核验完整。

## 评分（rubric 六维）

| 维度 | 分数 | 说明 |
|------|------|------|
| 数据准确性 | 15/20 | 大量数字核验通过且来源标注规范；但 patchedDependencies 18→12 事实错误、137.6 万行/538,933 与 out.log 不符、白名单「四个」实为五个、npm 发布日期差一天 |
| 结构完整性 | 17/20 | 8 必备章节齐全；架构章 4,018 汉字（≥2500 达标）；工程实践章 1,536 汉字 < rubric ≥2000 门槛 |
| 观点鲜明度 | 17/20 | ≥10 处「我认为/我的判断」；八条实践各带推荐度与适用边界，非单方面吹捧 |
| 可读性 | 17/20 | 配电箱意象成立且首尾回环；长短句交替；两处实测输出内嵌得当；收束金句有力 |
| 配图规范 | 6/10 | chart-1/2 引用规范、数据真实；cover.jpeg 未引用（孤儿图） |
| 时效性 | 9/10 | refresh.json 完整，口径统一锁定 2026-11-02 |
| **总分** | **81/100** | 及格线 85，未达标 |

## 结论
- **REVISE**
- 未达线维度：总分 81<85；数据准确性 15<18
- 硬失败：check_labs F5（notes 措辞误报）、cover 未引用、行数证据不一致、patchedDependencies 数字错误
- 回流建议：按 required_fixes 逐项修复后重跑 7 项脚本

## 知乎分享文案
三个月 26.8 万 star、0 个正式版，我把 DeepSeek Harness 的源码翻了一遍：连 agent loop 都是插件，「一切皆插件」到底是口号还是架构事实，答案在源码里。
