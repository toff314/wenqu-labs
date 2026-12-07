#!/usr/bin/env python3
"""lab-01: kimi-skills 两次快照（2026-04/05 vs 2026-10）目录级 diff 与领域分类统计"""
import subprocess, collections

REPO = "/home/yuanwu/kimi-skills"
MAY = "023fbf9"   # 2026-05-14，第一次快照的收尾状态
HEAD = "HEAD"     # 2026-10-26，第二次同步

def skill_dirs(rev):
    out = subprocess.run(
        ["git", "ls-tree", "-d", "--name-only", rev],
        cwd=REPO, capture_output=True, text=True).stdout
    return set(l for l in out.splitlines() if l and not l.startswith("."))

DOMAIN_RULES = [
    ("金融投研", ["stock", "equity", "fund", "etf", "invest", "valuation", "cashflow", "earnings", "commodit", "trading", "finance", "saas-metrics", "pricing"]),
    ("多Agent/Swarm", ["swarm", "pipeline"]),
    ("开发/代码", ["code", "dev", "git", "k8s", "kubectl", "terraform", "sql", "api", "webapp", "backend", "frontend", "tdd", "test", "refactor", "repo", "browser", "scrap", "playwright", "rust", "programming", "web-sec", "secure-code", "vuln", "load-", "perf"]),
    ("文档/演示生成", ["ppt", "slides", "docx", "pdf", "xlsx", "keynote", "doc-gen", "report-writing", "minutes"]),
    ("写作/内容", ["writing", "copy", "writer", "story", "speech", "rhetoric", "translate", "humanizer", "longread", "editor", "email", "newsletter", "post", "note-creator", "thread", "podcast", "script", "journalistic", "magazine"]),
    ("研究/学术", ["research", "paper", "sci-", "academic", "scholarly", "citation", "cite", "hypothesis", "deep-probe"]),
    ("营销/SEO/运营", ["seo", "marketing", "campaign", "landing", "lp-", "growth", "retention", "churn", "competitive", "competitor", "brand", "ad-", "audience"]),
    ("法律/合规", ["legal", "tos", "compliance", "regulatory", "nda", "contract"]),
    ("效率/办公", ["meeting", "okr", "sprint", "plan", "recap", "report-writer", "work-", "email-manager", "calendar", "resume", "cv-", "interview", "mock-", "anki", "flashcard", "bloom", "quiz", "adhd", "gantt", "timeline", "obsidian", "cronjob", "dataset", "outlier", "correlation", "regression", "chart", "viz", "diagram"]),
    ("设计/视觉", ["design", "sketch", "fashion", "theme", "ui-", "interface", "blueprint", "avatar", "photo", "video", "illustration", "logo"]),
]

def domain(name):
    n = name.lower()
    for dom, keys in DOMAIN_RULES:
        if any(k in n for k in keys):
            return dom
    return "其他"

may, head = skill_dirs(MAY), skill_dirs(HEAD)
added = sorted(head - may)
removed = sorted(may - head)
common = may & head

print(f"May 快照技能目录数: {len(may)}")
print(f"HEAD 快照技能目录数: {len(head)}")
print(f"新增: {len(added)}  移除: {len(removed)}  共同: {len(common)}")
print("\n=== 移除的 skill ===")
for s in removed:
    print("  -", s)
print("\n=== 新增 skill 按领域 ===")
by_dom = collections.defaultdict(list)
for s in added:
    by_dom[domain(s)].append(s)
for d, ss in sorted(by_dom.items(), key=lambda x: -len(x[1])):
    print(f"  [{d}] ({len(ss)}): {', '.join(ss)}")

def dist(skills):
    c = collections.Counter(domain(s) for s in skills)
    return c

cm, ch = dist(may), dist(head)
print("\n=== 领域分布对比 (May -> HEAD) ===")
for d in sorted(set(cm) | set(ch)):
    a, b = cm.get(d, 0), ch.get(d, 0)
    delta = b - a
    print(f"  {d:<16} {a:>3} -> {b:>3}  ({delta:+d})")

print("\n=== 特殊命名模式对比 ===")
for pat, label in [("-swarm", "swarm 多Agent"), ("^kimi", "kimi- 官方"), ("-cn$", "中文专用(-cn)"), ("-v2$", "版本化v2")]:
    import re
    rx = re.compile(pat)
    print(f"  {label:<14} May={sum(1 for s in may if rx.search(s))}  HEAD={sum(1 for s in head if rx.search(s))}")
