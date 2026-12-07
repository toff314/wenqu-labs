#!/usr/bin/env bash
# v02: git 考古 —— 反谄媚约束块是什么时候、由谁引入 EGM 的
set -uo pipefail
EGM="/home/yuanwu/zhihu-wiki/.build/egm"
cd "$EGM" || exit 1

echo "== EGM git archaeology: anti-sycophancy constraints =="
echo "repo: $EGM"
echo "HEAD: $(git rev-parse --short HEAD) $(git log -1 --format='%ci %s' | head -c 100)"
echo

echo "== 1. 引入 'No Glazing' 的提交（git log -S）=="
git log -S "No Glazing" --format="%h %ci %an %s" -- . | head -10
echo

echo "== 2. 引入 'Banned Apologies' 的提交 =="
git log -S "Banned Apologies" --format="%h %ci %an %s" -- . | head -10
echo

echo "== 3. 引入 'Default to Stress-Testing' 的提交 =="
git log -S "Default to Stress-Testing" --format="%h %ci %an %s" -- . | head -10
echo

echo "== 4. 克隆仓库总提交数与最近 5 条提交 =="
echo "total commits: $(git rev-list --count HEAD)"
git log --format="%h %ci %an %s" -5
echo

echo "== 5. 首次引入提交的改动统计 =="
FIRST=$(git log -S "No Glazing" --format="%h" -- . | tail -1)
echo "first commit introducing 'No Glazing': $FIRST"
if [ -n "$FIRST" ]; then
  git show --stat --format="%h %ci %an%n%s%n%b" "$FIRST" | head -25
fi
