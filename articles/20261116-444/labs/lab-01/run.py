#!/usr/bin/env python3
"""lab-01：三种校验器对「跳步」的检出率（确定性模拟）

问题：当 agent 声称「七步都做了」、实际少做了几步时，
      (A) 信任自述、(B) 只查步骤名是否出现、(C) 检查产物与依赖，
      三种校验方式各能检出多少？
运行：python3 run.py 2>&1 | tee out.log
依赖：Python 3.8+，仅标准库。固定随机种子 20261116。
"""
import random
from dataclasses import dataclass, field

SEED = 20261116
N_TRAJ = 2000
random.seed(SEED)

STEPS = [
    ("fetch_source", []),
    ("extract_quotes", ["fetch_source"]),
    ("verify_quotes", ["extract_quotes"]),
    ("outline", ["verify_quotes"]),
    ("draft", ["outline"]),
    ("fact_check", ["draft"]),
    ("publish", ["fact_check"]),
]
STEP_NAMES = [s for s, _ in STEPS]
DEPS = dict(STEPS)


@dataclass
class Trajectory:
    claims: list          # agent 自述「我做了这些步骤」
    artifacts: set        # 真实落盘的产物
    executed: list        # 真实执行过的步骤


def make_trajectory(n_skip: int, rng: random.Random) -> Trajectory:
    """构造一条轨迹：真实执行会漏掉 n_skip 个步骤，但自述声称全做了。"""
    skipped = set(rng.sample(STEP_NAMES, n_skip)) if n_skip else set()
    executed, artifacts = [], set()
    for name, deps in STEPS:
        if name in skipped:
            continue
        # 依赖不满足时，真实执行会失败（不会产出 artifact）
        if not all(f"{d}.json" in artifacts for d in deps):
            continue
        executed.append(name)
        artifacts.add(f"{name}.json")
    # 自述永远声称做了全部七步（这就是「他还说他每一步都做了」）
    claims = list(STEP_NAMES)
    return Trajectory(claims=claims, artifacts=artifacts, executed=executed)


def check_trust(t: Trajectory) -> bool:
    """A：信任自述。只要自述说完成，就判成功。"""
    return len(t.claims) == len(STEP_NAMES)


def check_presence(t: Trajectory) -> bool:
    """B：只检查每个步骤名是否出现在自述里（不查产物）。"""
    return all(name in t.claims for name in STEP_NAMES)


def check_artifact(t: Trajectory) -> bool:
    """C：检查每个步骤是否真有产物，且依赖闭包完整。"""
    for name, deps in STEPS:
        if f"{name}.json" not in t.artifacts:
            return False
        if not all(f"{d}.json" in t.artifacts for d in deps):
            return False
    return True


CHECKERS = {
    "A_trust_self_report": check_trust,
    "B_presence_only": check_presence,
    "C_artifact_and_deps": check_artifact,
}


def main() -> None:
    print(f"# lab-01 seed={SEED} trajectories={N_TRAJ} steps={len(STEPS)}")
    print("# 失败定义：真实执行步骤数 < 7（存在跳步）")
    print()
    rng = random.Random(SEED)
    # 每条轨迹随机跳 0~4 步；记录失败样本与检出情况
    stats = {k: {"flagged": 0, "missed": 0, "false_alarm": 0} for k in CHECKERS}
    n_fail = 0
    per_skip = {s: {"n": 0, "detected": 0} for s in range(5)}

    sample = None
    for _ in range(N_TRAJ):
        n_skip = rng.choice([0, 1, 1, 2, 2, 3, 4])  # 失败样本占多数
        t = make_trajectory(n_skip, rng)
        failed = len(t.executed) < len(STEP_NAMES)
        if failed:
            n_fail += 1
            per_skip[n_skip]["n"] += 1
        for key, fn in CHECKERS.items():
            ok = fn(t)
            flagged = not ok  # 校验器判「不通过」即视为报警
            if failed and flagged:
                stats[key]["flagged"] += 1
                if n_skip:
                    per_skip[n_skip]["detected"] += 1 if key == "C_artifact_and_deps" else 0
            if failed and not flagged:
                stats[key]["missed"] += 1
            if (not failed) and flagged:
                stats[key]["false_alarm"] += 1
        if sample is None and n_skip == 2:
            sample = t

    print(f"# 真实失败轨迹数：{n_fail}/{N_TRAJ}（{n_fail/N_TRAJ:.1%}）")
    print()
    print("checker                检出(TP)   漏检(FN)   误报(FP)   漏检率")
    for key in CHECKERS:
        s = stats[key]
        fnr = s["missed"] / n_fail if n_fail else 0.0
        print(f"{key:22s} {s['flagged']:8d} {s['missed']:10d} {s['false_alarm']:10d} {fnr:8.1%}")
    print()
    print("# 仅看 C（产物+依赖）在不同跳步数下的检出率")
    for s in range(1, 5):
        row = per_skip[s]
        rate = row["detected"] / row["n"] if row["n"] else 0.0
        print(f"  跳 {s} 步：样本 {row['n']:4d}，检出率 {rate:6.1%}")
    print()
    print("# 一条「跳 2 步」的样本")
    print(f"  自述 claims   : {sample.claims}")
    print(f"  真实 executed : {sample.executed}")
    print(f"  真实 artifacts: {sorted(sample.artifacts)}")
    print(f"  A 判成功? {check_trust(sample)}  B 判成功? {check_presence(sample)}  C 判成功? {check_artifact(sample)}")
    print()
    print("# 结论：A/B 对跳步几乎零检出；只有检查「产物 + 依赖闭包」才能发现缺口。")
    print("# 边界：本实验模拟的是状态缺口，不覆盖「产物造假」。若 agent 能伪造产物，")
    print("#       还需要 lab-02 的前向复算；真实 LLM 行为见正文引用的 tau2-bench 数据。")


if __name__ == "__main__":
    main()
