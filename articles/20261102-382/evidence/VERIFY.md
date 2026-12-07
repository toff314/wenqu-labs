# VERIFY.md — 任务 382 deepseek-harness 一手验证

每条断言：断言 → 方法 → 命令 → 输出 → 结论 → 不成立的条件。

## v01-env-check：发布产物运行门槛 + 插件树 dump（[实测]）

**断言 1**：仓库源码要求 Node >= 24.9.0（开发/构建门槛），但发布到 npm 的 `@deepseek-ai/dsh` 无 engines 限制，在 Node 22 上可直接安装并运行。
→ 方法：`npm view engines` + 隔离目录 `npm install` + 直接执行 bin。
→ 命令与输出：见 `v01-env-check/out.log`（`node -v` = v22.22.0；`npm install @deepseek-ai/dsh@latest` added 618 packages；`node lib/bin.js --version` → `0.2.1-rc.5`）。
→ 结论：成立。[实测]
→ 不成立的条件：DeepSeek 后续在 package.json 补上 engines 字段并随发布生效。

**断言 2**：`npx @deepseek-ai/dsh` 存在名字冲突坑——不带 `-p` 时 npx 可能解析到同名的 legacy 包 `dsh`（打出 10.2.2 的版本号，非 dsh 版本）。
→ 方法：直接运行 `npx -y @deepseek-ai/dsh --version` 观察输出。
→ 输出：`10.2.2`（见 out.log），与 dsh 版本线（0.2.x）明显不符。
→ 结论：成立。[实测]
→ 不成立的条件：npm/npx 解析策略变化或 legacy 包被弃用下架。

**断言 3**：headless profile 的组合插件树为 98 个插件配置行，且 patch 分层可见（`dsh-base` 被 `dsh-headless` patch）。
→ 方法：`DSH_HOME=<隔离目录> node lib/bin.js --profile headless --dump-config`，完整输出存 `v01-env-check/headless-dump-full.txt`（382 行，98 个 `- id:` 行）。
→ 结论：成立。[实测]

## v02-source-facts：仓库规模计数（[源码]）

**断言 4**：仓库共 372 个 workspace 叶子包（packages/*/*/package.json）、约 2,020 个测试文件、8 个 vitest 根配置、32 个 GitHub Actions workflow、52 个 packages 顶层目录、TS+TSX 合计约 137.6 万行（其中 src/ 生产代码 538,933 行）。
→ 方法：`find`/`wc` 计数，命令与输出见 `v02-source-facts/out.log`。
→ 结论：成立（测试文件计数口径为 *.test.ts/*.test.tsx/*.spec.ts，不同口径可能 ±10%）。[源码]

## v03-star-growth：Star 增长曲线（[实测]）

**断言 5**：dsh 开源当日 1 小时约 4,782★，36 小时内约 86,359★，2026-10-27 约 263,347★，2026-11-02 实测 268,539★（gh api）。
→ 方法：Wayback Machine CDX 索引 64 个仓库页快照（`cdx.json`），等距抽取 16 个快照解析 HTML 内嵌 `"stargazerCount"`（`wayback-stars.json`）。
→ 结论：成立。快照解析为真实历史页面数据，非估算。[实测]
→ 不成立的条件：快照页面缓存的是当时 star 数（GitHub 官方渲染），视为当时刻真值。

## 环境

见 `env.txt`。
