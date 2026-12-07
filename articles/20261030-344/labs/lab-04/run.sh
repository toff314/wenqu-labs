#!/bin/bash
# lab-04: 提交时间线 —— 提交者/日期/规模 churn
cd /home/yuanwu/kimi-skills
echo "=== 按作者提交数 ==="
git shortlog -sn HEAD
echo
echo "=== 按日提交数 ==="
git log --date=short --pretty=%ad | sort | uniq -c
echo
echo "=== 两次快照之间的休眠期 ==="
git log --date=short --pretty='%ad %h %s' | head -20
