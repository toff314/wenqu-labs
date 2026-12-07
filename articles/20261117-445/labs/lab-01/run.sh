#!/usr/bin/env bash
set -o pipefail
start=$(date +%s)
python3 lint_questionnaire.py ../data/questionnaire_v2.md 2>&1 | tee out.log
code=${PIPESTATUS[0]}
echo "exit_code=${code} elapsed=$(( $(date +%s) - start ))s" | tee -a out.log
exit "$code"
