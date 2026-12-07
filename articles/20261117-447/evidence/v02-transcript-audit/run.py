#!/usr/bin/env python3
"""v02 · 访谈逐字稿的四类缺陷与流程表述审计

问题：一场 33 分钟访谈里，「幻觉 / 跳步 / 迎合 / 编造」四类缺陷各被提到多少次、
     首次出现在哪个时间锚点？「六步写论文」的拆解是否真的落在逐字稿里？
方法：只读原始逐字稿，按说话人时间戳切段，统计关键词计数与首现位置，并抽取
     含「六步 / 流程 / skills / 硬性」的原文行号。
边界：词频是字面计数，不等于概念权重；ASR 逐字稿存在误识，005:39 之前的内容
     因平台权限缺失，不在统计范围内。
"""
import json
import re
import time

SRC = "/home/yuanwu/notes/meetings/2026-11-14-token-economy-interview/raw/transcript.md"
DEFECTS = ["幻觉", "跳步", "迎合", "编造"]
FLOW_WORDS = ["流程", "skills", "硬性", "六步", "Review", "严谨", "沙盒", "权限", "token", "词元"]


def main():
    t0 = time.time()
    text = open(SRC, encoding="utf-8").read()
    lines = text.splitlines()
    stamps = re.findall(r"\*\*(?:袁兀|刘海霞)\s+(\d{2}:\d{2})\*\*", text)

    def first_stamp(word):
        for i, line in enumerate(lines):
            if word in line:
                for j in range(i, -1, -1):
                    m = re.search(r"\*\*(?:袁兀|刘海霞)\s+(\d{2}:\d{2})\*\*", lines[j])
                    if m:
                        return m.group(1)
                return "n/a"
        return "n/a"

    defect_rows = [
        {"word": w, "count": text.count(w), "first_stamp": first_stamp(w)}
        for w in DEFECTS
    ]
    flow_rows = [
        {"word": w, "count": text.count(w), "first_stamp": first_stamp(w)}
        for w in FLOW_WORDS
    ]
    six_lines = [i + 1 for i, l in enumerate(lines)
                 if re.search(r"六步|六步|先找资料|整理素材|写作技巧", l)]

    print("v02 · 逐字稿审计（只读原始文件，字面计数）")
    print("source=notes/meetings/2026-11-14-token-economy-interview/raw/transcript.md")
    print("lines=%d chars=%d speaker_stamps=%d visible_range=05:39-39:13" %
          (len(lines), len(text), len(stamps)))
    print("defect|count|first_stamp")
    for r in defect_rows:
        print("%s|%d|%s" % (r["word"], r["count"], r["first_stamp"]))
    print("flow_word|count|first_stamp")
    for r in flow_rows:
        print("%s|%d|%s" % (r["word"], r["count"], r["first_stamp"]))
    print("")
    print("六步/素材类原文行号: %s" % six_lines[:12])
    print("")
    print("CHART_DATA=" + json.dumps({
        "defects": [r["word"] for r in defect_rows],
        "counts": [r["count"] for r in defect_rows],
    }, ensure_ascii=False))
    print("exit=0 elapsed=%.3fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
