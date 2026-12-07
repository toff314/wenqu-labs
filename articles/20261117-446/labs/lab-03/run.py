#!/usr/bin/env python3
# lab-03：追问路由器——把"下一句该问什么"写成可执行规则
# 依赖：Python 3.10+ 标准库。
# 输入：受访者的一段回答；输出：下一句最该问什么。
# 再用它回放原访谈，标出"本可以追问、但实际没追"的位置。

import re
from pathlib import Path

TRANSCRIPT = Path(
    "/home/yuanwu/notes/meetings/2026-11-14-token-economy-interview/raw/transcript.md"
)
SPEAKER = re.compile(r"^\*\*(刘海霞|袁兀)\s+(\d{2}:\d{2})\*\*\s*$")

NUM = re.compile(
    r"\d+|[一二三四五六七八九十百千万亿两半]+"
    r"(?:步|个|年|星期|周|天|小时|分钟|%|B|倍|块|集|部分|点|层|条)"
)
PROPN = ["deepseek", "kimi", "红果", "豆包", "飞书", "work buddy", "奇安信",
         "北邮", "agent", "skills", "sandbox", "token", "云安全", "flash"]
SCENE = ["地铁", "学校", "公司", "网上", "论文", "短剧", "沙盒", "容器", "服务器", "快递"]
VERB = ["写", "跑", "刷", "核对", "授权", "发", "做", "看", "搜", "训练",
        "整理", "判断", "编码", "测试", "部署"]

EXTERNAL_STAT = re.compile(r"(\d+(?:\.\d+)?%|[一二三四五六七八九十百千万亿两半]+成|超过|日活|用户)")
EXTERNAL_SUBJ = ["中国", "国内", "国外", "用户", "平台", "市场", "行业", "大家", "日活", "超过"]
SRC_MARK = ["统计", "来源", "报告", "调查", "机构", "谁", "哪家", "数据"]
DEFECT = ["幻觉", "跳步", "编造", "迎合", "出错", "问题", "缺陷"]
EXAMPLE = ["比如", "例子", "哪次", "一次", "场景", "具体"]
TIME = ["最近", "去年", "今年", "之前", "当时", "那天", "上个月", "以前", "刚开始"]
BEHAV = ["做过", "用了", "试过", "跑过", "写过", "开始做", "后来", "于是", "曾经", "已经做"]


def parse(path: Path):
    utts, cur = [], None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        m = SPEAKER.match(line)
        if m:
            if cur:
                utts.append(cur)
            cur = {"speaker": m.group(1), "ts": m.group(2), "text": ""}
            continue
        if line.startswith("## "):
            if cur:
                utts.append(cur)
                cur = None
            continue
        if cur is not None and line:
            cur["text"] += line
    if cur:
        utts.append(cur)
    return utts


def density(text: str) -> float:
    tl = text.lower()
    m = (len(NUM.findall(text)) * 2
         + sum(tl.count(p) for p in PROPN) * 2
         + sum(text.count(s) for s in SCENE)
         + sum(text.count(v) for v in VERB) * 0.5)
    return m / (len(text) / 100) if text else 0.0


def route(text: str):
    t = text
    if (EXTERNAL_STAT.search(t) and any(k in t for k in EXTERNAL_SUBJ)
            and not any(k in t for k in SRC_MARK)):
        return "数据来源追问", "这个数字是谁统计的？哪家平台、什么时段？"
    if any(k in t for k in DEFECT) and not any(k in t for k in EXAMPLE):
        return "案例追问", "能举个你实际遇到的例子吗？当时是什么情况？"
    if density(t) < 4 and not any(k in t for k in TIME):
        return "具体场景追问", "最近一次具体是什么情况？能说个场景吗？"
    if not any(k in t for k in BEHAV):
        return "行为追问", "你为此做过什么？后来怎么解决的？"
    if not NUM.search(t):
        return "量化追问", "这件事如果不用 AI，你要花多久？省下来的时间用来干什么？"
    return "反例追问", "有没有反例？有没有哪次它没帮上忙？"


ACTUAL_HIT = {
    "数据来源追问": ["谁", "来源", "统计", "数据", "哪家"],
    "案例追问": ["例子", "比如", "哪次", "一次", "具体"],
    "具体场景追问": ["具体", "最近", "哪次", "场景"],
    "行为追问": ["做过", "后来", "怎么解决", "怎么用", "用来", "干什么"],
    "量化追问": ["多久", "多少", "几", "时间"],
    "反例追问": ["反例", "没帮", "不好", "恼火"],
}

TARGETS = ["08:28", "09:07", "10:36", "12:39", "18:30", "24:45", "31:59"]


def main() -> int:
    utts = parse(TRANSCRIPT)
    print("=" * 66)
    print("追问路由器：回放原访谈，看哪些追问被漏掉了")
    print("=" * 66)
    print("规则优先级：数据来源 > 案例 > 具体场景 > 行为 > 量化 > 反例")
    print()

    gaps = 0
    for i, u in enumerate(utts):
        if u["speaker"] != "袁兀" or u["ts"] not in TARGETS:
            continue
        nxt = next((utts[j] for j in range(i + 1, len(utts))
                    if utts[j]["speaker"] == "刘海霞"), None)
        typ, probe = route(u["text"])
        actual = nxt["text"] if nxt else ""
        hit = any(k in actual for k in ACTUAL_HIT[typ])
        if not hit:
            gaps += 1
        print(f"[{u['ts']}] dens={density(u['text']):.2f}")
        print(f"  路由器 → {typ}：{probe}")
        print(f"  实际下一句[{nxt['ts'] if nxt else '-'}]：{actual[:52]}")
        print(f"  判定：{'命中同类追问' if hit else '未命中，属于可追未追'}")
        print()

    print("-" * 66)
    print(f"7 段关键回答中，路由器的建议有 {gaps} 段未被实际追问覆盖。")
    print("其中 12:39 后的例子是受访者在 13:15 自己补的——沉默替代了追问；")
    print("但 31:59 的『中国 50% token 用于短剧』直到访谈结束都没问来源。")
    print()
    print("结论：")
    print("  1) 追问不是越多越好，而是要在'该换层'的时候换层：")
    print("     听到抽象判断 → 追场景；听到场景 → 追行为；听到行为 → 追量化。")
    print("  2) 路由器最有价值的产出不是'多问一句'，而是标出'哪一句没问'。")
    print("  3) 规则会误报：受访者主动补充时，沉默比追问更好。")
    print()
    print("边界：规则只做关键词判断，不理解语义；它给的是'候选追问'，")
    print("      不是标准答案。真实访谈仍需人来决定问不问、何时闭嘴。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
