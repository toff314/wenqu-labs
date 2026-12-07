#!/usr/bin/env bash
# Lab 04: tail-biased cap + recall recovery
# Shows: 1000-line build output keeps head 50 + tail 200, preserves the final
# error, records the elision marker, and stores the full output for `rtk recall`.
set -euo pipefail

RTK_BIN="${RTK_BIN:-/home/yuanwu/zhihu-wiki/.work/rtk416/bin/rtk}"
WORK="$(cd "$(dirname "$0")" && pwd)/work"
rm -rf "$WORK"; mkdir -p "$WORK"

python3 - "$WORK" <<'PY'
import json, sys
work = sys.argv[1]
lines = [f"info: processed item {i}" for i in range(1000)]
lines.append("error: the thing that matters")
raw = "\n".join(lines) + "\n"
open(f"{work}/bigterm.txt", "w").write(raw)
ev = {
    "hook_event_name": "PostToolUse",
    "tool_name": "Bash",
    "tool_input": {"command": "some-build-command"},
    "tool_response": {"stdout": raw, "stderr": "", "isImage": False},
}
open(f"{work}/bash.event.json", "w").write(json.dumps(ev))
PY

mkdir -p "$WORK/home/.config/rtk" "$WORK/home/.local/share"
cat > "$WORK/home/.config/rtk/pipeline.toml" <<'EOF'
[pipeline]
extends = "rtk:posthook"
EOF

cd "$WORK"
echo "## rtk version"; "$RTK_BIN" --version; echo

HOME="$WORK/home" XDG_CONFIG_HOME="$WORK/home/.config" \
  "$RTK_BIN" hook claude < bash.event.json > bash.out.json

python3 - <<'PY'
import json, re
raw = open("bigterm.txt", "rb").read()
out = json.load(open("bash.out.json"))["hookSpecificOutput"]["updatedToolOutput"]["stdout"]
enc = out.encode()
def tok(n): return -(-n // 4)
print(f"raw {len(raw)} B (~{tok(len(raw))} tok) -> {len(enc)} B (~{tok(len(enc))} tok), "
      f"savings {(1-len(enc)/len(raw))*100:.1f}%")
print("output lines:", out.count("\n"))
print("contains final error:", "error: the thing that matters" in out)
print("contains elision marker:", bool(re.search(r"\[\d+ lines elided\]", out)))
print("contains recall hint:", bool(re.search(r"\[full output: rtk recall [0-9a-f]+\]", out)))
print("\n-- first 2 lines --")
print("\n".join(out.splitlines()[:2]))
print("\n-- around the elision marker --")
lines = out.splitlines()
for i, line in enumerate(lines):
    if "elided" in line:
        print("\n".join(lines[max(0, i - 1):i + 2]))
        break
print("\n-- last 4 lines --")
print("\n".join(lines[-4:]))
m = re.search(r"rtk recall ([0-9a-f]+)", out)
open("hash.txt", "w").write(m.group(1) if m else "")
PY

echo
echo "## recall the elided head (first 3 lines)"
HASH="$(cat hash.txt)"
HOME="$WORK/home" XDG_CONFIG_HOME="$WORK/home/.config" "$RTK_BIN" recall "$HASH" --lines 3
echo
echo "## recall the hidden middle (lines 500..505)"
HOME="$WORK/home" XDG_CONFIG_HOME="$WORK/home/.config" "$RTK_BIN" recall "$HASH" --from 500 | head -6
echo
echo "## recall store index"
HOME="$WORK/home" XDG_CONFIG_HOME="$WORK/home/.config" "$RTK_BIN" recall --list | head -5
