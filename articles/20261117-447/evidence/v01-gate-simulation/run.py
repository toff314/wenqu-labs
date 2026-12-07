#!/usr/bin/env python3
"""v01 · 六步流程在五种约束强度下的漏步逃逸

问题：把「请务必按顺序执行六步」写进提示词，与把六步拆成可校验的中间产物，
     在「图省事跳过一步」发生时，交付结果有什么差别？
方法：固定随机种子，模拟 N 次六步流程。每个中间步骤以 SKIP_P 的概率被跳过；
     五种约束强度分别统计交付数、完整交付数、静默缺陷数、被拦下数与可查出的缺件数。
边界：SKIP_P 与「自陈清单有一半机会被顺手勾上」均为模拟设定，不是任何真实模型的
     实测参数。本实验只检验一条确定性事实：外部校验器能否把静默漏步变成显式失败。
     它不评测模型能力，也不预测真实 agent 的漏步率。
"""
import json
import random
import time

SEED = 20261117
N = 1000
SKIP_P = 0.18
STEPS = ["找资料", "整理素材", "写作技巧", "判断素材真实性", "整理思路与理论", "编写"]
LEVELS = ["仅提示词", "可见自陈清单", "中间产物可查", "确定性门禁", "门禁+失败即停+重做"]


def execute(rng, level):
    artifacts = []
    for i, step in enumerate(STEPS):
        skip = i < len(STEPS) - 1 and rng.random() < SKIP_P
        if not skip:
            artifacts.append(step)
            continue
        if level == "可见自陈清单":
            # 自陈清单有一半机会被顺手勾上：勾选了，但产物不存在
            if rng.random() < 0.5:
                artifacts.append("CLAIM_ONLY:" + step)
            continue
        if level in ("确定性门禁", "门禁+失败即停+重做"):
            if level == "门禁+失败即停+重做" and rng.random() >= SKIP_P:
                artifacts.append(step)
                continue
            return artifacts, True
    return artifacts, False


def real_artifacts(arts):
    return [a for a in arts if not a.startswith("CLAIM_ONLY:")]


def main():
    t0 = time.time()
    rng = random.Random(SEED)
    rows = []
    for level in LEVELS:
        delivered = complete = silent = found = blocked = 0
        real_sum = 0
        for _ in range(N):
            arts, was_blocked = execute(rng, level)
            if was_blocked:
                blocked += 1
                continue
            delivered += 1
            real = real_artifacts(arts)
            real_sum += len(real)
            if len(real) == len(STEPS):
                complete += 1
            elif level in ("仅提示词", "可见自陈清单"):
                silent += 1
            else:
                found += 1
        rows.append({
            "level": level,
            "delivered": delivered,
            "complete": complete,
            "silent_defect": silent,
            "found_missing": found,
            "blocked": blocked,
            "escape_rate": round(silent / N, 4),
            "avg_real_artifacts": round(real_sum / delivered, 2) if delivered else 0,
        })

    print("v01 · 六步流程漏步逃逸模拟（固定种子，非真实模型评测）")
    print("seed=%d N=%d SKIP_P=%.2f steps=%d" % (SEED, N, SKIP_P, len(STEPS)))
    print("level|delivered|complete|silent_defect|found_missing|blocked|escape|avg_arts")
    for r in rows:
        print("%s|%d|%d|%d|%d|%d|%.4f|%.2f" % (
            r["level"], r["delivered"], r["complete"], r["silent_defect"],
            r["found_missing"], r["blocked"], r["escape_rate"], r["avg_real_artifacts"]))
    print("")
    print("legend: escape = silent_defect / N ; silent_defect = 已交付且漏步但交付物看不出来")
    print("结论：确定性门禁不提高模型能力，它把静默漏步改写为显式停止。")
    print("")
    print("CHART_DATA=" + json.dumps({
        "levels": [r["level"] for r in rows],
        "escape": [round(r["escape_rate"] * 100, 2) for r in rows],
        "complete": [r["complete"] for r in rows],
        "delivered": [r["delivered"] for r in rows],
    }, ensure_ascii=False))
    print("exit=0 elapsed=%.3fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
