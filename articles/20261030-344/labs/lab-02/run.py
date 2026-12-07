#!/usr/bin/env python3
"""lab-02: 仓库卫生与规模指标 —— node_modules 清除、文件规模、frontmatter 字段、描述长度"""
import subprocess, statistics, re

REPO = "/home/yuanwu/kimi-skills"
MAY, HEAD = "023fbf9", "HEAD"

def git(args):
    return subprocess.run(["git"] + args, cwd=REPO, capture_output=True, text=True).stdout

def files(rev, path="."):
    return git(["ls-tree", "-r", "--name-only", rev, "--", path]).splitlines()

for rev, label in [(MAY, "May 快照(023fbf9)"), (HEAD, "HEAD (6ccf8d1)")]:
    fs = files(rev)
    nm = [f for f in fs if "node_modules" in f]
    print(f"== {label} ==")
    print(f"  总文件数: {len(fs)}")
    print(f"  node_modules 文件数: {len(nm)} ({100*len(nm)/max(len(fs),1):.1f}%)")
    print(f"  SKILL.md 数: {len([f for f in fs if f.endswith('SKILL.md')])}")

# frontmatter 字段统计 @HEAD
print("\n== frontmatter 顶层字段频次 @HEAD ==")
fm = git(["grep", "-h", "^[a-zA-Z_]*:", HEAD, "--", "*/SKILL.md"])
fields = collections.Counter() if False else None
import collections
cnt = collections.Counter(l.split(":")[0] for l in fm.splitlines() if l.strip())
for k, v in cnt.most_common(12):
    print(f"  {k:<14} {v}")

# description 长度分布 @HEAD
descs = []
for f in files(HEAD):
    if f.endswith("SKILL.md"):
        content = git(["show", f"{HEAD}:{f}"])
        m = re.search(r"^description:\s*\n((?:\s+.+\n)+)", content, re.M)
        if m:
            descs.append(len(" ".join(m.group(1).split())))
        else:
            m2 = re.search(r"^description:\s*(.+)$", content, re.M)
            if m2:
                descs.append(len(m2.group(1)))
print(f"\n== description 长度(chars) @HEAD: n={len(descs)} ==")
if descs:
    print(f"  min={min(descs)} p50={int(statistics.median(descs))} mean={int(statistics.mean(descs))} max={max(descs)}")

# license 字段
lic = git(["grep", "-l", "^license:", HEAD, "--", "*/SKILL.md"]).splitlines()
print(f"\n含 license 字段的 SKILL.md: {len(lic)} 个")
