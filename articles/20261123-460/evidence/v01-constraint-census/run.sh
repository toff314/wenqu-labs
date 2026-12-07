#!/usr/bin/env bash
# v01: 扫描 EGM 仓库，普查反谄媚约束短语在哪些文件中出现、各出现多少次
set -uo pipefail
EGM="/home/yuanwu/zhihu-wiki/.build/egm"
echo "== EGM constraint census =="
echo "repo: $EGM"
echo

PHRASES=(
  "Default to Stress-Testing"
  "No Glazing"
  "Critique First"
  "Echo-Chamber"
  "Generate Counter-Arguments"
  "Earn Your Agreement"
  "Banned Adjectives"
  "Banned Apologies"
)

echo "== 1. 每个约束短语命中的文件数与总次数（全仓库 .md，排除 .git）=="
for p in "${PHRASES[@]}"; do
  files=$(grep -rl --include="*.md" --exclude-dir=.git -- "$p" "$EGM" 2>/dev/null | wc -l)
  total=$(grep -r --include="*.md" --exclude-dir=.git -- "$p" "$EGM" 2>/dev/null | wc -l)
  printf "%-32s files=%-3s occurrences=%s\n" "$p" "$files" "$total"
done
echo

echo "== 2. 'No Glazing' 命中的文件清单 =="
grep -rl --include="*.md" --exclude-dir=.git -- "No Glazing" "$EGM" | sed "s|$EGM/||"
echo

echo "== 3. skills/ 目录下每个技能是否包含全部 6 条核心约束（精确措辞）=="
CORE=("Default to Stress-Testing" "No Glazing" "Critique First" "Echo-Chamber" "Banned Adjectives" "Banned Apologies")
for d in "$EGM"/skills/*/; do
  name=$(basename "$d")
  missing=""
  for c in "${CORE[@]}"; do
    if ! grep -rq --include="*.md" -- "$c" "$d" 2>/dev/null; then
      missing="$missing [$c]"
    fi
  done
  if [ -z "$missing" ]; then
    echo "$name: ALL 6 core constraints present (verbatim)"
  else
    echo "$name: MISSING ->$missing"
  fi
done
echo

echo "== 3b. 概念级覆盖：含 sycophan/glazing/apolog 任一概念的技能 =="
grep -rl --include="*.md" --exclude-dir=.git -i -E "sycophan|glazing|flattering|polite apolog" "$EGM/skills" | sed "s|$EGM/||"
echo

echo "== 3c. egm-lite 的变体措辞（Non-Sycophantic Posture）=="
grep -n -A 2 -i "Non-Sycophantic Posture" "$EGM/skills/egm-lite/SKILL.md"
echo

echo "== 4. agents/ 目录（子代理人格）是否也携带同一组约束 =="
for d in "$EGM"/agents/*.md; do
  name=$(basename "$d")
  hits=0
  for c in "${CORE[@]}"; do
    grep -q -- "$c" "$d" && hits=$((hits+1))
  done
  echo "$name: $hits/6 core constraints"
done
echo

echo "== 5. 抽查 egm-brainstorm 与 egm-review 的约束条目措辞（剥离条目编号后比较）=="
norm() {
  grep -A 2 -- "Default to Stress-Testing" "$1" | sed -E 's/^[0-9]+\.\s*//' | tr -s ' \n' ' ' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//'
}
A=$(norm "$EGM/skills/egm-brainstorm/SKILL.md")
B=$(norm "$EGM/skills/egm-review/SKILL.md")
echo "brainstorm: ${A:0:140}..."
echo "review    : ${B:0:140}..."
if [ "$A" = "$B" ]; then
  echo "RESULT: identical wording across skills (numbering stripped)"
else
  echo "RESULT: wording differs between skills"
fi
