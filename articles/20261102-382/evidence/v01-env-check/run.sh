#!/usr/bin/env bash
# v01-env-check：发布产物运行门槛 + headless 插件树 dump
# 方法见 VERIFY.md 断言 1/2/3。在 Node 22 隔离环境执行。
set -x
node -v
npm -v

# 断言 1：npm 包 engines 限制（预期为空）
npm view @deepseek-ai/dsh engines || true

# 最新发布版本与 dist-tags
npm view @deepseek-ai/dsh version dist-tags --json

# 断言 2：npx 名字冲突（预期打出 legacy 包 dsh 的版本 10.2.2）
npx -y @deepseek-ai/dsh --version || true

# bin 映射
npm view @deepseek-ai/dsh bin main exports --json

# 仓库声明的 engines（源码克隆路径，按实际位置调整）
grep -A2 '"engines"' ../../repo/package.json || true
grep -B1 -A3 '"engines"' ../../repo/package.json || true

# 断言 1：隔离目录干净安装
ISOLATED="$(mktemp -d)"
cd "$ISOLATED"
npm install @deepseek-ai/dsh@latest
echo "install exit=$?"
node node_modules/@deepseek-ai/dsh/lib/bin.js --version
echo "run exit=$?"

# 断言 3：headless profile 插件树 dump（98 个 - id: 行）
DSH_HOME="$ISOLATED/dsh-home" node node_modules/@deepseek-ai/dsh/lib/bin.js --profile headless --dump-config
echo "dump exit=$?"
