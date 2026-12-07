#!/usr/bin/env bash
# Lab 01: grep output — raw vs RTK grep-group (CLI pipe + real PostToolUse hook)
# Requires: rtk >= 1.1.0, python3 >= 3.9, grep
set -euo pipefail

RTK_BIN="${RTK_BIN:-/home/yuanwu/zhihu-wiki/.work/rtk416/bin/rtk}"
WORK="$(cd "$(dirname "$0")" && pwd)/work"
rm -rf "$WORK"; mkdir -p "$WORK/src"

# Deterministic fixture: 3 files × 30 matches, each line ~60 chars
python3 - "$WORK" <<'PY'
import os, sys
work = sys.argv[1]
for d in ("a", "b", "c"):
    os.makedirs(f"{work}/src/{d}", exist_ok=True)
    lines = [
        f"fn match_{i:02d}() {{ /* TODO: refactor this long line with boilerplate */ }}"
        for i in range(1, 31)
    ]
    open(f"{work}/src/{d}/mod.rs", "w").write("\n".join(lines) + "\n")
with open(f"{work}/src/a/mod.rs") as f:
    pass
raw = []
for d in ("a", "b", "c"):
    for i, line in enumerate(open(f"{work}/src/{d}/mod.rs"), 1):
        raw.append(f"{work}/src/{d}/mod.rs:{i}:{line.rstrip()}")
open(f"{work}/grep_raw.txt", "w").write("\n".join(raw) + "\n")
PY

# RTK needs a sandbox HOME so the real user's config never leaks in
mkdir -p "$WORK/home/.config/rtk" "$WORK/home/.local/share"
cat > "$WORK/home/.config/rtk/pipeline.toml" <<'EOF'
[pipeline]
extends = "rtk:posthook"
EOF

cd "$WORK"

echo "## rtk version"
"$RTK_BIN" --version
echo

echo "## raw grep-style output"
wc -c grep_raw.txt
head -3 grep_raw.txt
echo

echo "## path A: rtk pipe -f grep (CLI pipe mode)"
"$RTK_BIN" pipe -f grep < grep_raw.txt > grep_pipe.txt
wc -c grep_pipe.txt
head -12 grep_pipe.txt
echo

echo "## path B: real PostToolUse hook (Grep event)"
python3 - <<'PY'
import json
content = open("grep_raw.txt").read()
event = {
    "hook_event_name": "PostToolUse",
    "tool_name": "Grep",
    "tool_input": {"file_path": "src"},
    "tool_response": {"mode": "content", "content": content},
}
open("grep_event.json", "w").write(json.dumps(event))
PY
HOME="$WORK/home" XDG_CONFIG_HOME="$WORK/home/.config" \
  "$RTK_BIN" hook claude < grep_event.json > grep_hook.json
python3 - <<'PY'
import json
raw = open("grep_raw.txt", "rb").read()
pipe = open("grep_pipe.txt", "rb").read()
hook = json.load(open("grep_hook.json"))
out = hook["hookSpecificOutput"]["updatedToolOutput"]["content"].encode()
def tok(n):  # RTK's estimator: ceil(bytes / 4)
    return -(-n // 4)
for name, data in (("raw", raw), ("pipe", pipe), ("hook", out)):
    print(f"{name:>5}: {len(data):>6} bytes | ~{tok(len(data)):>5} tokens (bytes/4)")
print(f"savings pipe: {(1-len(pipe)/len(raw))*100:.1f}%")
print(f"savings hook: {(1-len(out)/len(raw))*100:.1f}%")
print("hook header:", out.decode().splitlines()[0])
PY
