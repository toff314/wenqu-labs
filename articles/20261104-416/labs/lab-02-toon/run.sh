#!/usr/bin/env bash
# Lab 02: TOON shape gate — uniform flat array vs nested JSON
# Shows: TOON wins on flat arrays, loses to minify on nested data, and the
# engine refuses to force the "fancier" encoding when it is not smaller.
set -euo pipefail

RTK_BIN="${RTK_BIN:-/home/yuanwu/zhihu-wiki/.work/rtk416/bin/rtk}"
WORK="$(cd "$(dirname "$0")" && pwd)/work"
rm -rf "$WORK"; mkdir -p "$WORK"

python3 - "$WORK" <<'PY'
import json, sys
work = sys.argv[1]
flat = [
    {"id": i, "name": f"user{i}", "email": f"u{i}@example.com",
     "active": i % 2 == 0, "score": i * 1.5}
    for i in range(120)
]
open(f"{work}/flat.json", "w").write(json.dumps(flat, indent=2))

nested = {
    "meta": {"version": 1, "tags": ["a", "b"]},
    "items": [{"id": i, "nested": {"x": i, "y": [i, i + 1]}} for i in range(120)],
}
open(f"{work}/nested.json", "w").write(json.dumps(nested, indent=2))

for name in ("flat", "nested"):
    content = open(f"{work}/{name}.json").read()
    ev = {
        "hook_event_name": "PostToolUse",
        "tool_name": "Read",
        "tool_input": {"file_path": f"{name}.json"},
        "tool_response": {"file": {"content": content}},
    }
    open(f"{work}/{name}.event.json", "w").write(json.dumps(ev))
PY

# sandbox A: enable the built-in json chain (base64-elide + toon)
mkdir -p "$WORK/home_toon/.config/rtk" "$WORK/home_toon/.local/share"
cat > "$WORK/home_toon/.config/rtk/pipeline.toml" <<'EOF'
[pipeline]
extends = "rtk:posthook"

[[hook.after_tool.read]]
name = "json-reads-on"
when = { format = "json" }
use = ["json"]
EOF

# sandbox B: minify-json only, as a baseline
mkdir -p "$WORK/home_min/.config/rtk" "$WORK/home_min/.local/share"
cat > "$WORK/home_min/.config/rtk/pipeline.toml" <<'EOF'
[pipeline]

[[hook.after_tool.read]]
name = "json-minify-only"
when = { format = "json" }
use = ["minify-json"]
EOF

cd "$WORK"
echo "## rtk version"; "$RTK_BIN" --version; echo

echo "## raw file sizes"
wc -c flat.json nested.json
echo

echo "## real PostToolUse hook output (json chain: base64-elide + toon)"
for name in flat nested; do
  HOME="$WORK/home_toon" XDG_CONFIG_HOME="$WORK/home_toon/.config" \
    "$RTK_BIN" hook claude < "$name.event.json" > "$name.hook.json"
  python3 - "$name" <<'PY'
import json, sys
name = sys.argv[1]
raw = open(f"{name}.json", "rb").read()
out = json.load(open(f"{name}.hook.json"))["hookSpecificOutput"]["updatedToolOutput"]["file"]["content"].encode()
def tok(n): return -(-n // 4)
print(f"[{name}] raw {len(raw)} B (~{tok(len(raw))} tok) -> {len(out)} B (~{tok(len(out))} tok), "
      f"savings {(1-len(out)/len(raw))*100:.1f}%")
print(f"[{name}] first 90 chars: {out[:90].decode(errors='replace')!r}")
PY
done
echo

echo "## baseline: minify-json only (rtk pipeline bench)"
for name in flat nested; do
  echo "-- $name --"
  HOME="$WORK/home_min" XDG_CONFIG_HOME="$WORK/home_min/.config" \
    "$RTK_BIN" pipeline bench "$name.json"
done
echo

echo "## interpretation"
python3 - <<'PY'
import json
flat = open("flat.hook.json").read()
nested = open("nested.hook.json").read()
flat_c = json.loads(flat)["hookSpecificOutput"]["updatedToolOutput"]["file"]["content"]
nested_c = json.loads(nested)["hookSpecificOutput"]["updatedToolOutput"]["file"]["content"]
print("flat  starts with TOON tabular header:", flat_c.startswith("[120]{id,name,email,active,score}:"))
print("nested starts with '{' (minified JSON):", nested_c.lstrip().startswith("{"))
PY
