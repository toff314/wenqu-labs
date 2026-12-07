#!/bin/bash
# A2.5 验证 3：渲染 Simon 仓库里的 2024 年历史 SVG，与 2026 年本次实测对比
# 取样：gpt-3.5-turbo(2024 垫底) / claude-3-5-sonnet-20240620(2024-10 Simon 盛赞) / gemini-exp-1206(2024 末)
set -x
for f in gpt-3.5-turbo claude-3-5-sonnet-20240620 gemini-exp-1206; do
  curl -s -x http://127.0.0.1:1081 -o "$f.svg" "https://raw.githubusercontent.com/simonw/pelican-bicycle/main/$f.svg"
  echo "$f download exit=$? size=$(wc -c < $f.svg)"
  rsvg-convert -w 800 -h 600 "$f.svg" -o "$f.png" 2>&1
  echo "$f render exit=$?"
  python3 ../v02-geometry-audit/audit.py "$f.svg"
done
ls -la *.png
