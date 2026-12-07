#!/usr/bin/env bash
# v02-source-facts：仓库规模计数（需在源码克隆 repo/ 下执行）
# 方法与断言对应关系记录于本目录同级的验证清单文件（断言 4）。
cd "$(dirname "$0")/../../repo"

echo "## workspace leaf packages under packages/*/*/package.json"
find packages -mindepth 3 -maxdepth 3 -name package.json | wc -l

echo "## apps packages"
find apps -mindepth 2 -maxdepth 2 -name package.json 2>/dev/null | wc -l

echo "## test files (.test.ts/.test.tsx/.spec.ts)"
find packages apps -name '*.test.ts' -o -name '*.test.tsx' -o -name '*.spec.ts' | wc -l

echo "## vitest configs at root"
ls vitest*.config.ts

echo "## github workflows"
ls .github/workflows/*.y*ml | wc -l

echo "## capability groups under packages/"
ls -d packages/*/ | wc -l

echo "## TS/TSX total lines (excluding node_modules, fixed aggregation)"
find packages apps -name '*.ts' -o -name '*.tsx' | grep -v node_modules | tr '\n' '\0' | xargs -0 wc -l | tail -1

echo "## src-only TS+TSX lines (production code)"
find packages -path '*/src/*' \( -name '*.ts' -o -name '*.tsx' \) | grep -v node_modules | tr '\n' '\0' | xargs -0 wc -l | tail -1

echo "## native prebuilt dirs"
ls native/system/prebuilds 2>/dev/null || ls native/*/prebuilds 2>/dev/null || true

echo "## root package.json version"
grep '"version"' package.json | head -1
