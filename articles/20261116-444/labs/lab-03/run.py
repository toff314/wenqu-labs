#!/usr/bin/env python3
"""lab-03：步骤变长时的「注意力衰减」与硬检查点的作用（确定性模拟）

问题：当任务从 5 步涨到 40 步，(1) 至少漏一步的概率如何变化？
      (2) 每步加一个「产物检查点 + 重试」后，端到端完成率能拉回多少？
运行：python3 run.py 2>&1 | tee out.log
依赖：Python 3.8+，仅标准库。固定随机种子 20261116。
说明：本 lab 模拟的是「随位置下降的执行概率」，用于量化长链条风险，
      不是对某个具体模型的测量；真实模型的长链表现见正文引用的
      Inverse Scaling in Test-Time Compute（arXiv:2507.14417）。
"""
import random

SEED = 20261116
TRIALS = 5000
BASE = 0.99          # 第一步的执行概率
DECAY = 0.18         # 到末步时下降的幅度
RETRY_P = 0.90       # 检查点发现缺口后，单次重试补上的概率
MAX_RETRY = 2


def p_step(i: int, n: int) -> float:
    if n <= 1:
        return BASE
    return BASE - DECAY * (i / (n - 1))


def run_once(n: int, rng: random.Random, checkpoint: bool):
    """返回 (全部完成?, 静默漏步数)。"""
    silent = 0
    for i in range(n):
        done = rng.random() < p_step(i, n)
        if done:
            continue
        if not checkpoint:
            silent += 1          # 没做，但对外仍声称做了
            continue
        # 有检查点：发现缺口，最多重试 MAX_RETRY 次
        repaired = False
        for _ in range(MAX_RETRY):
            if rng.random() < RETRY_P:
                repaired = True
                break
        if not repaired:
            return False, silent  # 硬门禁：停下来，不谎报完成
    return True, silent


def main() -> None:
    print(f"# lab-03 seed={SEED} trials={TRIALS} base={BASE} decay={DECAY} retry={RETRY_P}")
    print()
    print("步数  无检查点:至少漏一步  无检查点:平均漏步  有检查点:完成率  有检查点:静默漏步")
    rng = random.Random(SEED)
    for n in (5, 10, 20, 40):
        any_skip = 0
        total_skip = 0
        ckpt_done = 0
        ckpt_silent = 0
        for _ in range(TRIALS):
            ok, silent = run_once(n, rng, checkpoint=False)
            if silent > 0:
                any_skip += 1
            total_skip += silent
            ok2, silent2 = run_once(n, rng, checkpoint=True)
            if ok2:
                ckpt_done += 1
            ckpt_silent += silent2
        print(f"{n:4d} {any_skip/TRIALS:20.1%} {total_skip/TRIALS:16.2f} "
              f"{ckpt_done/TRIALS:16.1%} {ckpt_silent/TRIALS:18.1f}")
    print()
    print("# 解读：步数翻倍，漏步概率不是线性上升；到 40 步时「一次不漏」已接近小概率事件。")
    print("#       检查点不提升单步能力，但把「静默漏步」变成「显式停下/重试」，")
    print("#       代价是完成率受重试预算约束——这正是工程上要权衡的地方。")
    print("# 边界：DECAY/RETRY_P 是假设参数；结论的方向（长链风险上升、检查点消除静默失败）")
    print("#       不依赖具体取值，但绝对数值会随参数变化。")


if __name__ == "__main__":
    main()
