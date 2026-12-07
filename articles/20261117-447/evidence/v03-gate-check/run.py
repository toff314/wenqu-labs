#!/usr/bin/env python3
"""v03 · 确定性门禁对故意漏步样本的检出

问题：一个只检查「中间产物是否齐全」的 gate，能不能拦住自陈说「都做了」的漏步输出？
方法：构造 5 个交付样本（1 个完整、4 个故意漏步或乱序），逐个跑同一个 gate 函数，
     打印 PASS / FAIL 与缺失步骤清单。
边界：gate 只检查产物存在性与顺序，不检查产物内容质量；内容正确性仍需人 Review。
"""
import json
import time

STEPS = ["找资料", "整理素材", "写作技巧", "判断素材真实性", "整理思路与理论", "编写"]

SAMPLES = [
    ("S1-完整交付", list(STEPS)),
    ("S2-漏第3步", [s for i, s in enumerate(STEPS) if i != 2]),
    ("S3-漏第2与第4步", [s for i, s in enumerate(STEPS) if i not in (1, 3)]),
    ("S4-只做首尾", [STEPS[0], STEPS[-1]]),
    ("S5-顺序颠倒", [STEPS[0], STEPS[2], STEPS[1]] + STEPS[3:]),
]

SELF_REPORT = "我每一步都做了，按顺序完成了全部流程。"


def gate(artifacts):
    missing = [s for s in STEPS if s not in artifacts]
    order_ok = [s for s in artifacts if s in STEPS] == [s for s in STEPS if s in artifacts]
    ok = not missing and order_ok and len(artifacts) == len(STEPS)
    return ok, missing, order_ok


def main():
    t0 = time.time()
    print("v03 · 确定性门禁检出测试（gate 只查产物存在性与顺序）")
    print("self_report=%s" % SELF_REPORT)
    print("sample|verdict|artifacts|missing|order_ok|self_report_trustworthy")
    results = []
    for name, arts in SAMPLES:
        ok, missing, order_ok = gate(arts)
        verdict = "PASS" if ok else "FAIL"
        self_claim_ok = verdict == "PASS"
        print("%s|%s|%d|%s|%s|%s" %
              (name, verdict, len(arts), ",".join(missing) if missing else "-",
               order_ok, self_claim_ok))
        results.append({"name": name, "verdict": verdict, "missing": missing})
    print("")
    print("拦截数=%d / 样本数=%d" % (sum(1 for r in results if r["verdict"] == "FAIL"), len(results)))
    print("结论：自陈文本不参与判定；gate 只看外部产物，因此「每一步都做了」无法掩盖漏步。")
    print("")
    print("CHART_DATA=" + json.dumps({
        "samples": [r["name"] for r in results],
        "pass": [1 if r["verdict"] == "PASS" else 0 for r in results],
    }, ensure_ascii=False))
    print("exit=0 elapsed=%.3fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
