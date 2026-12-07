#!/bin/bash
# A2.5 验证 2：几何约束审计——用脚本量化检查 LLM 盲画的 SVG 是否满足自行车可识别性共识
# 检查项对齐 Dylan Castillo 实验中裁判标记的缺件类型：等大双轮/轮子落地/辐条/车架/身体/喙朝向
set -x
python3 --version
python3 audit.py ../v01-llm-attempt/pelican-kimi-2026.svg
echo "audit exit=$?"
