#!/usr/bin/env bash
set -o pipefail
start=$(date +%s%N)
for r in 1 2 3; do python3 bench.py; done 2>&1 | tee out.log
rc=${PIPESTATUS[0]}
end=$(date +%s%N)
echo "EXIT=$rc  ELAPSED=$(( (end-start)/1000000 ))ms" | tee -a out.log
exit $rc
