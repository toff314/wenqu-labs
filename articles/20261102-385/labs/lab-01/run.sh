#!/usr/bin/env bash
# lab-01: 仓库量化画像 —— star 时间线 / 文件行数配比 / 日均增速
set -euo pipefail
REPO=/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261102/385/repo
echo "== gh api 实测（2026-11-02）=="
gh api repos/multica-ai/andrej-karpathy-skills --jq '"stars=\(.stargazers_count) forks=\(.forks_count) open_issues=\(.open_issues_count) created=\(.created_at) pushed=\(.pushed_at) license=\(.license) size_kb=\(.size)"'
echo
echo "== 提交数 / 贡献者数 =="
echo "commits=$(gh api 'repos/multica-ai/andrej-karpathy-skills/commits?per_page=100' --jq 'length')"
echo "contributors=$(gh api repos/multica-ai/andrej-karpathy-skills/contributors --jq 'length')"
echo
echo "== 文件行数配比 =="
wc -l "$REPO"/CLAUDE.md "$REPO"/EXAMPLES.md "$REPO"/README.md "$REPO"/README.zh.md "$REPO"/CURSOR.md "$REPO"/skills/karpathy-guidelines/SKILL.md
echo
echo "== 核心/示例配比 =="
python3 -c "
claude=sum(1 for _ in open('$REPO/CLAUDE.md'))
examples=sum(1 for _ in open('$REPO/EXAMPLES.md'))
print(f'EXAMPLES.md / CLAUDE.md = {examples}/{claude} = {examples/claude:.2f}x')
total=claude+examples+171+171+28+67
print(f'全仓 6 个 markdown 合计 = {total} 行')
"
echo
echo "== star 平均增速 =="
python3 -c "
from datetime import date
d0=date(2026,1,27); d1=date(2026,11,2)
days=(d1-d0).days
print(f'{days} 天累计 228108 star -> 平均 {228108/days:.0f} star/天')"
