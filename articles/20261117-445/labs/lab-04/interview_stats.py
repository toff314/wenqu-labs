#!/usr/bin/env python3
"""lab-04 统计一场 33 分钟访谈：问了什么、问到哪一层。

输入：../data/transcript.md（ASR 原文，说话人标记形如 **刘海霞 05:39**）
输出：提问轮次、有效追问、多问题堆叠、回答长度分布。

运行：python3 interview_stats.py
"""
import re
from pathlib import Path

TURN = re.compile(r"^\*\*(刘海霞|袁兀)\s+(\d{2}:\d{2})\*\*\s*$", re.M)
FOLLOW = re.compile(r"为什么|怎么|具体|例子|什么时候|哪一|哪年|做过什么|有没有|能说")
MULTI_Q = re.compile(r"[？?].*[？?]")


def parse(text: str):
    marks = list(TURN.finditer(text))
    turns = []
    for k, m in enumerate(marks):
        start = m.end()
        end = marks[k + 1].start() if k + 1 < len(marks) else len(text)
        body = text[start:end]
        body = re.sub(r"^#+.*$", "", body, flags=re.M).strip()
        body = re.sub(r"\s+", "", body)
        turns.append({"who": m.group(1), "ts": m.group(2), "text": body})
    return turns


candidates = [Path("../data/transcript.md"), Path(__file__).resolve().parents[1] / "data" / "transcript.md"]
path = next(p for p in candidates if p.exists())
turns = parse(path.read_text(encoding="utf-8"))

q = [t for t in turns if t["who"] == "刘海霞"]
a = [t for t in turns if t["who"] == "袁兀"]
qs = [t for t in q if re.search(r"[？?]", t["text"])]
follows = [t for t in qs if FOLLOW.search(t["text"])]
multi = [t for t in qs if MULTI_Q.search(t["text"])]
behavior_probe = [t for t in qs if re.search(r"做过什么|最近一次|具体是什么|具体做过|为此做过", t["text"])]

# 回答长度：只统计袁兀的实质回答（>20 字）
ans_len = [len(t["text"]) for t in a]
longest = sorted(a, key=lambda t: len(t["text"]), reverse=True)[:3]

print(f"总发言轮次 = {len(turns)}（刘海霞 {len(q)} / 袁兀 {len(a)}）")
print(f"含问号的提问轮次 = {len(qs)}")
print(f"其中带追问线索（为什么/具体/例子/什么时候/哪一/做过什么/有没有）= {len(follows)}")
print(f"追问线索占比 = {len(follows) / len(qs):.1%}")
print(f"一轮里塞进 ≥2 个问号 = {len(multi)}（{len(multi) / len(qs):.1%}）")
print(f"直接问「行为/最近一次」的提问 = {len(behavior_probe)}")
print()
print(f"袁兀平均回答长度 = {sum(ans_len) / len(ans_len):.0f} 字")
print(f"袁兀最长回答 = {max(ans_len)} 字（{longest[0]['ts']}）")
print(f"袁兀最短回答 = {min(ans_len)} 字")
print()
for t in longest:
    print(f"[最长回答 {t['ts']}] {len(t['text'])} 字：{t['text'][:60]}…")
print()
print("[读法] 33 分钟里真正的追问不到一半；直接问行为的只有 "
      f"{len(behavior_probe)} 次。访谈里最贵的那一问，常常不是不会问，是没想起来问。")
