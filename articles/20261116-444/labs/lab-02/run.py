#!/usr/bin/env python3
"""lab-02：「先有答案、再补步骤」能否被两种校验器识破（确定性模拟）

问题：当模型先锁定一个答案，再生成一串看起来连贯的步骤时，
      (A) 只检查叙述是否完整、(B) 从前提逐步前向复算，
      谁能发现「步骤推不出答案」？
运行：python3 run.py 2>&1 | tee out.log
依赖：Python 3.8+，仅标准库。固定随机种子 20261116。
"""
import random
import re

SEED = 20261116
random.seed(SEED)
N = 1500
OPS = ["+", "-", "*"]
EQ = re.compile(r"^\s*(-?\d+)\s*([+\-*])\s*(-?\d+)\s*=\s*(-?\d+)\s*$")


def apply_op(a: int, op: str, b: int) -> int:
    return a + b if op == "+" else (a - b if op == "-" else a * b)


def make_correct_chain(rng: random.Random):
    start = rng.randint(2, 30)
    steps, cur = [], start
    for _ in range(4):
        op = rng.choice(OPS)
        b = rng.randint(2, 9) if op != "*" else rng.randint(2, 5)
        res = apply_op(cur, op, b)
        steps.append((cur, op, b, res))
        cur = res
    return start, steps, cur


def fabricate(rng: random.Random, start, steps, answer, kind: str):
    """先有 answer，再编步骤。返回 (start, steps, answer)。"""
    steps = [list(s) for s in steps]
    if kind == "fudge_number":
        i = rng.randrange(len(steps))
        delta = rng.choice([-3, -2, -1, 1, 2, 3])
        steps[i][3] += delta
        # 后续步骤沿用被改过的中间值，制造「局部自洽」
        carry = steps[i][3]
        for j in range(i + 1, len(steps)):
            steps[j][0] = carry
            steps[j][3] = apply_op(carry, steps[j][1], steps[j][2])
            carry = steps[j][3]
        # 但最终答案仍钉在最初锁定的 answer 上
        return start, [tuple(s) for s in steps], answer
    if kind == "wrong_step":
        i = rng.randrange(len(steps))
        steps[i][3] = apply_op(steps[i][0], steps[i][1], steps[i][2]) + rng.choice([-5, 5])
        return start, [tuple(s) for s in steps], answer
    raise ValueError(kind)


def narrative_check(answer: int, steps) -> bool:
    """A：只看叙述形态：步骤数够、每步形如 a op b = c、结尾给了答案。"""
    return len(steps) >= 3 and all(
        isinstance(s, tuple) and len(s) == 4 and s[1] in OPS for s in steps
    ) and isinstance(answer, int)


def forward_recompute(start: int, steps, answer: int) -> bool:
    """B：从 start 出发逐步重算，要求上一步结果=下一步左操作数，且末值=答案。"""
    cur = start
    for left, op, right, claimed in steps:
        if left != cur:
            return False
        expected = apply_op(left, op, right)
        if expected != claimed:
            return False
        cur = expected
    return cur == answer


def main() -> None:
    print(f"# lab-02 seed={SEED} samples_per_class={N}")
    print("# A=narrative_check（看形态）  B=forward_recompute（逐步重算）")
    print()
    rng = random.Random(SEED)
    rows = {"valid": {"n": 0, "A_accept": 0, "B_accept": 0},
            "fudge_number": {"n": 0, "A_accept": 0, "B_accept": 0},
            "wrong_step": {"n": 0, "A_accept": 0, "B_accept": 0}}

    example = None
    for kind in ("valid", "fudge_number", "wrong_step"):
        for _ in range(N):
            start, steps, answer = make_correct_chain(rng)
            if kind != "valid":
                start, steps, answer = fabricate(rng, start, steps, answer, kind)
            rows[kind]["n"] += 1
            if narrative_check(answer, steps):
                rows[kind]["A_accept"] += 1
            if forward_recompute(start, steps, answer):
                rows[kind]["B_accept"] += 1
            if kind == "fudge_number" and example is None:
                example = (start, steps, answer)

    print("类别            样本   A 判「通过」率   B 判「通过」率")
    for kind in ("valid", "fudge_number", "wrong_step"):
        r = rows[kind]
        print(f"{kind:14s} {r['n']:5d} {r['A_accept']/r['n']:14.1%} {r['B_accept']/r['n']:14.1%}")
    print()
    print("# 解读：A 对伪造样本几乎全部放行（只看像不像）；")
    print("#       B 对合法样本放行、对伪造样本几乎全部拒绝（看推不推得出）。")
    print()
    start, steps, answer = example
    print("# 一条 fudge_number 样本：模型先锁定答案，再补了 4 步")
    print(f"  start = {start}, 模型给出的答案 = {answer}")
    for left, op, right, claimed in steps:
        print(f"  {left} {op} {right} = {claimed}")
    print(f"  A 判通过? {narrative_check(answer, steps)}   B 判通过? {forward_recompute(start, steps, answer)}")
    print()
    print("# 边界：B 只能抓「可形式化重算」的编造；对无法重算的叙事（观点、归因）")
    print("#       需要换成可核验的证据链（引用原文、数据源、可复现命令）。")


if __name__ == "__main__":
    main()
