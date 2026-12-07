#!/bin/bash
# A2.5 验证 1：LLM（本 Agent，Kimi）亲自接受「鹈鹕骑车测试」
# Prompt（Simon Willison 2024-10-25 原版）：Generate an SVG of a pelican riding a bicycle
# 过程：模型一次性盲写出 pelican-kimi-2026.svg（无任何视觉反馈），随后用 rsvg-convert 渲染成 PNG 验收
set -x
python3 -c "import sys; print('python', sys.version)"
rsvg-convert --version
# 统计 SVG 基本特征
grep -c '<circle' pelican-kimi-2026.svg
grep -c '<line' pelican-kimi-2026.svg
grep -c '<path' pelican-kimi-2026.svg
grep -c '<!--' pelican-kimi-2026.svg
wc -c pelican-kimi-2026.svg
# 渲染（盲画验收时刻）
rsvg-convert -w 800 -h 600 pelican-kimi-2026.svg -o pelican-kimi-2026.png 2>&1
echo "render exit=$?"
ls -la pelican-kimi-2026.png
