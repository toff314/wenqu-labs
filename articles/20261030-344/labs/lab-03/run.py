#!/usr/bin/env python3
"""lab-03: 近似重复 skill 检测 —— 名称 token 重叠 + 描述 Jaccard 相似度"""
import subprocess, re, itertools, collections

REPO = "/home/yuanwu/kimi-skills"
HEAD = "HEAD"

def git(args):
    return subprocess.run(["git"] + args, cwd=REPO, capture_output=True, text=True).stdout

dirs = sorted(set(git(["ls-tree", "-d", "--name-only", HEAD]).splitlines()) - {".git"} - {d for d in [""]})
dirs = [d for d in dirs if d and not d.startswith(".")]

def get_desc(d):
    c = git(["show", f"{HEAD}:{d}/SKILL.md"])
    m = re.search(r"^description:\s*\n((?:[ \t]+.+\n)+)", c, re.M)
    if m:
        return " ".join(m.group(1).split())
    m2 = re.search(r"^description:[ >-]*\s*(.+)$", c, re.M)
    return m2.group(1) if m2 else ""

STOP = set("skill the and for with a an to of in on use user when users all is are be can that this from as at or by into via".split())

def tokens(s):
    return set(w for w in re.split(r"[^a-z0-9]+", s.lower()) if len(w) > 2 and w not in STOP)

descs = {d: get_desc(d) for d in dirs}
toks = {d: tokens(d + " " + descs[d][:300]) for d in dirs}

pairs = []
for a, b in itertools.combinations(dirs, 2):
    ta, tb = toks[a], toks[b]
    if not ta or not tb:
        continue
    j = len(ta & tb) / len(ta | tb)
    if j >= 0.45:
        pairs.append((j, a, b))

pairs.sort(reverse=True)
print(f"技能目录数: {len(dirs)}")
print(f"Jaccard >= 0.45 的近似重复对: {len(pairs)}")
print("\n=== Top 15 近似重复对 ===")
for j, a, b in pairs[:15]:
    print(f"  {j:.2f}  {a:<28} <-> {b}")

# 完全相同描述检测
by_desc = collections.defaultdict(list)
for d, desc in descs.items():
    key = desc[:120]
    if key:
        by_desc[key].append(d)
print("\n=== 描述前120字符完全相同的 skill 组 ===")
n_groups = 0
for k, v in by_desc.items():
    if len(v) > 1:
        n_groups += 1
        print(f"  ×{len(v)}: {', '.join(v)}")
print(f"共 {n_groups} 组")
