#!/usr/bin/env python3
"""lab-01 问卷 linter：把一份 Markdown 问卷解析成题项类型，并计算态度:行为比。

运行：python3 lint_questionnaire.py ../data/questionnaire_v2.md
依赖：Python 3.10+，仅标准库。
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

# ---- 1. 规则表：只写「能判定的」，判不了的落到 fact，不硬猜 ----
BEHAVIOR_CUES = [
    "过去一年", "过去一个月", "过去 7 天", "最近一次", "最近一个月",
    "做过", "用过", "转发过", "改变过", "讨论过", "学过", "换了", "开始用",
    "有没有", "第一次用", "频率", "有几天", "使用 AI 做什么", "从哪些渠道",
    "通常会",
]
TRACKING_CUES = ["愿意留", "半年后"]
ATTITUDE_CUES = [
    "担心", "认为", "觉得", "希望", "信任", "可靠", "客观", "最需要",
    "期待", "建议", "符合", "影响最大", "关系", "怎么看", "感受",
]
TIME_ANCHOR = re.compile(r"过去\s*[一二三四五六七八九十0-9]+\s*(?:天|周|个月|年)|最近\s*(?:一次|一个月|7 天)|半年后")
WEAK_ANCHOR = re.compile(r"经常|通常|一般|总是|差不多|大概|往往|时不时")
OPEN_ENDED = re.compile(r"开放填空|限\s*\d+\s*字|一句建议|具体建议|您会说什么")
NUMBERED = re.compile(r"^(\d{1,2})\.\s+(.+?)\s*$")


def classify(stem: str) -> str:
    if any(c in stem for c in TRACKING_CUES):
        return "tracking"
    if OPEN_ENDED.search(stem):
        return "open"
    if any(c in stem for c in BEHAVIOR_CUES):
        return "behavior"
    if any(c in stem for c in ATTITUDE_CUES):
        return "attitude"
    return "fact"


def parse(md: str) -> list[dict]:
    section = "未分组"
    items: list[dict] = []
    for line in md.splitlines():
        s = line.strip()
        if s.startswith("#"):
            section = s.lstrip("# ").strip()
            if "问卷设计自检" in section or "三条设计原则" in section:
                break
            continue
        m = NUMBERED.match(s)
        if not m:
            continue
        num, stem = int(m.group(1)), m.group(2)
        stem = re.sub(r"\*\*【新增】\*\*", "", stem).strip()
        kind = classify(stem)
        items.append({
            "no": num,
            "section": section,
            "stem": stem,
            "type": kind,
            "time_anchor": bool(TIME_ANCHOR.search(stem)),
            "weak_anchor": bool(WEAK_ANCHOR.search(stem)),
            "open_ended": bool(OPEN_ENDED.search(stem)),
        })
    return items


def summarize(items: list[dict]) -> dict:
    c = Counter(i["type"] for i in items)
    att, beh = c["attitude"], c["behavior"]
    ratio = None if beh == 0 else round(att / beh, 2)
    behavior = [i for i in items if i["type"] == "behavior"]
    return {
        "total": len(items),
        "by_type": dict(sorted(c.items())),
        "attitude_behavior_ratio": "∞ (0 behavior)" if ratio is None else f"{ratio} : 1",
        "behavior_with_time_anchor": sum(i["time_anchor"] for i in behavior),
        "behavior_total": len(behavior),
        "weak_anchor_items": [i["no"] for i in items if i["weak_anchor"]],
        "open_ended_items": [i["no"] for i in items if i["open_ended"]],
    }


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "../data/questionnaire_v2.md")
    items = parse(path.read_text(encoding="utf-8"))
    stats = summarize(items)
    print(f"# file: {path.name}")
    print(f"{'题号':<4}{'类型':<10}{'时间锚':<7}{'题干'}")
    for i in items:
        stem = i["stem"][:44] + ("…" if len(i["stem"]) > 44 else "")
        print(f'{i["no"]:<5}{i["type"]:<11}{"Y" if i["time_anchor"] else "-":<8}{stem}')
    print("\n# summary")
    print(json.dumps(stats, ensure_ascii=False, indent=2))

    # CI 门禁：态度:行为 > 4:1 视为配比失衡（返回 1）
    ok = True
    if stats["behavior_total"] == 0:
        ok = False
    elif stats["by_type"].get("attitude", 0) / stats["behavior_total"] > 4:
        ok = False
    print(f"\n[gate] attitude:behavior <= 4:1 -> {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
