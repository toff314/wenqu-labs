#!/usr/bin/env bash
set -o pipefail
start=$(date +%s)
python3 interview_stats.py 2>&1 | tee out.log
code=${PIPESTATUS[0]}
echo "exit_code=${code} elapsed=$(( $(date +%s) - start ))s" | tee -a out.log
exit "$code"
