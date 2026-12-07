#!/usr/bin/env bash
# Lab 03: log aggregation + adjacent-only dedup
# Shows: severity summarisation on real logs, [xN] collapse, and the deliberate
# refusal to dedup non-adjacent repeats (structure preservation).
set -euo pipefail

RTK_BIN="${RTK_BIN:-/home/yuanwu/zhihu-wiki/.work/rtk416/bin/rtk}"
WORK="$(cd "$(dirname "$0")" && pwd)/work"
rm -rf "$WORK"; mkdir -p "$WORK"

python3 - "$WORK" <<'PY'
import sys
work = sys.argv[1]
lines = ["warning: unused import in module_x"] * 40
lines.append("Downloading   0%\rDownloading  25%\rDownloading  50%\rDownloading  75%\rDownloading 100% done")
lines += [f"info: processed item {i}" for i in range(300)]
lines.append("error: the thing that matters")
block = "\n".join(lines) + "\n"
open(f"{work}/app.log", "w").write(block)
open(f"{work}/app2.log", "w").write(block * 20)

# adjacent vs non-adjacent repeats, for the dedup method itself
open(f"{work}/adjacent.txt", "w").write("warning: retry\n" * 40 + "done\n")
open(f"{work}/interleaved.txt", "w").write(("warning: retry\ndone\n") * 40)
PY

mkdir -p "$WORK/home/.config/rtk" "$WORK/home/.local/share"
cat > "$WORK/home/.config/rtk/pipeline.toml" <<'EOF'
[pipeline]
extends = "rtk:posthook"
EOF

cd "$WORK"
echo "## rtk version"; "$RTK_BIN" --version; echo

echo "## log aggregation: rtk pipe -f log"
for f in app.log app2.log; do
  "$RTK_BIN" pipe -f log < "$f" > "$f.rtk.txt"
  raw=$(wc -c < "$f")
  out=$(wc -c < "$f.rtk.txt")
  python3 - "$f" "$raw" "$out" <<'PY'
import sys
f, raw, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def tok(n): return -(-n // 4)
print(f"[{f}] raw {raw} B (~{tok(raw)} tok) -> {out} B (~{tok(out)} tok), savings {(1-out/raw)*100:.2f}%")
PY
  head -8 "$f.rtk.txt"
  echo
done

echo "## adjacent-only dedup: rtk pipeline bench (term chain)"
for f in adjacent.txt interleaved.txt; do
  echo "-- $f --"
  HOME="$WORK/home" XDG_CONFIG_HOME="$WORK/home/.config" "$RTK_BIN" pipeline bench "$f"
done
