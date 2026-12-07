#!/usr/bin/env python3
"""lab-04：把流程钉死后，多花的 token 值不值（tiktoken 真实计数）

问题：一步到位 vs 七步流水线 vs 七步+逐步校验，三者 token 成本差多少？
      把「跳步导致的返工」算进去之后，哪种更便宜？
运行：python3 run.py 2>&1 | tee out.log
依赖：Python 3.8+，tiktoken==0.14.0（cl100k_base）。
价格假设：输入 ¥2/百万 token、输出 ¥8/百万 token，仅用于算相对比例。
返工假设：一步到位按 tau2-bench 单控制域 45–48% 失败率取 46%；
          硬流程 + 校验按 4% 失败率（示例工程目标值，非实测）。
"""
import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")
PRICE_IN = 2.0 / 1_000_000
PRICE_OUT = 8.0 / 1_000_000

STEPS = [
    ("找资料", "检索并列出 8 条可核验来源，标注 URL 与日期。"),
    ("整理素材", "把来源拆成事实点，逐条标注出处。"),
    ("写作技巧", "给出结构、叙事节奏、术语表与禁用词。"),
    ("真实性判断", "对每个事实点做交叉核验，标记存疑。"),
    ("整理思路", "画出论证链，标明每个论点依赖的证据。"),
    ("撰写", "按大纲成文，事实点必须带引用。"),
    ("校对", "逐条核对引用、数字、图表与正文一致性。"),
]

ARTIFACT = {
    "找资料": "来源清单：" + "；".join(f"来源{i} https://example.org/{i} 2026-11-{i:02d}" for i in range(1, 9)),
    "整理素材": "事实点：" + "；".join(f"F{i}=可核验陈述{i}（来源{i}）" for i in range(1, 13)),
    "写作技巧": "结构：问题→机制→实验→工程解法→成本→反模式；禁用词：赋能、闭环、颠覆。",
    "真实性判断": "核验：" + "；".join(f"F{i}=通过/存疑" for i in range(1, 13)),
    "整理思路": "论证链：跳步→静默失败→检查点→产物校验→成本权衡。",
    "撰写": "正文草稿。" * 120,
    "校对": "校对记录：引用 12 条、数字 9 个、图表 4 张，差异 0。",
}


def toks(s: str) -> int:
    return len(ENC.encode(s))


def count_one_shot() -> tuple[int, int]:
    prompt = "请一步到位写完一篇 8000 字技术教程，主题：AI 的跳步与编造。" + "要求：数据准确、有代码、有引用。" * 20
    out = "（模型直接输出全文）" * 200
    return toks(prompt), toks(out)


def count_pipeline(with_verifier: bool) -> tuple[int, int]:
    tin = tout = 0
    history = ""
    for name, instruction in STEPS:
        prompt = f"步骤：{name}。{instruction}\n已有材料：{history[-1200:]}"
        tin += toks(prompt)
        tout += toks(ARTIFACT[name])
        history += ARTIFACT[name]
        if with_verifier:
            vp = f"校验步骤「{name}」的产物是否满足验收清单；不通过则指出缺口。产物：{ARTIFACT[name]}"
            tin += toks(vp)
            tout += toks("校验结论：通过；缺口：无。")
    return tin, tout


def cost(tin: int, tout: int) -> float:
    return tin * PRICE_IN + tout * PRICE_OUT


def main() -> None:
    print("# lab-04 tiktoken cl100k_base；价格假设 输入¥2/M、输出¥8/M")
    print()
    rows = []
    for label, (tin, tout), fail in [
        ("一步到位", count_one_shot(), 0.46),
        ("七步流水线", count_pipeline(False), 0.10),
        ("七步+逐步校验", count_pipeline(True), 0.04),
    ]:
        c = cost(tin, tout)
        expected = c / (1 - fail)  # 失败则整单重做
        rows.append((label, tin, tout, c, fail, expected))
    print("方案            输入tok  输出tok   单次成本¥   失败率   含返工期望¥")
    for label, tin, tout, c, fail, exp in rows:
        print(f"{label:12s} {tin:8d} {tout:8d} {c:10.4f} {fail:8.0%} {exp:12.4f}")
    base = rows[0][3]
    print()
    print("相对单次成本（以「一步到位」=1.00）：")
    for label, tin, tout, c, fail, exp in rows:
        print(f"  {label:12s} 单次 {c/base:5.2f}x   含返工 {exp/rows[0][5]:5.2f}x")
    print()
    print("# 解读：硬流程把输入 token 抬高，但因为每步产物短、上下文受控，")
    print("#       总成本并未按步数线性翻倍；把返工算进去后，")
    print("#       「七步+逐步校验」的期望成本反而低于「一步到位」。")
    print("# 边界：返工率是假设值（46% 引 tau2-bench 单控制域失败率，4% 是工程目标）；")
    print("#       价格随厂商/缓存/批量折扣变化，结论只看相对关系，不外推绝对金额。")


if __name__ == "__main__":
    main()
