#!/usr/bin/env bash
# lab-04: CURSOR.md:26-28 同步契约验证 —— 三文件四原则是否逐字一致 + LICENSE 检查
set -euo pipefail
R=/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261102/385/repo
TMPD=/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261102/385/labs/lab-04/tmp
mkdir -p "$TMPD"
echo "== 1) 三份文件中原则正文的差异（应为空=完全同步）=="
# 抽取每个文件从 '## 1. Think Before Coding' 到文件尾，去掉 frontmatter/标题差异
for f in CLAUDE.md .cursor/rules/karpathy-guidelines.mdc skills/karpathy-guidelines/SKILL.md; do
  awk '/^## 1\. Think Before Coding/,0' "$R/$f" > "$TMPD/principles_$(basename $f).txt"
done
diff "$TMPD/principles_CLAUDE.md.txt" "$TMPD/principles_karpathy-guidelines.mdc.txt" && echo "CLAUDE.md vs .mdc: IDENTICAL" || echo "CLAUDE.md vs .mdc: DIFFER"
diff "$TMPD/principles_CLAUDE.md.txt" "$TMPD/principles_SKILL.md.txt" && echo "CLAUDE.md vs SKILL.md: IDENTICAL" || echo "CLAUDE.md vs SKILL.md: DIFFER"
echo
echo "== 2) LICENSE 存在性 =="
ls "$R"/LICENSE* 2>/dev/null || echo "根目录无 LICENSE 文件"
grep -n '"license": "MIT"' "$R"/.claude-plugin/plugin.json
grep -n '^MIT License' "$R"/README.md || true
echo
echo "== 3) README 安装命令中的 org 名（迁移残留检查）=="
grep -n 'forrestchang' "$R"/README.md | head -5
