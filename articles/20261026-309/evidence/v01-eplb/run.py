#!/usr/bin/env python3
"""Single-layer, pure-Python reproduction of the EPLB greedy objective.

Why this lab exists:
- `deepinfer/model_executor/eplb/policy.py` needs torch, which is not available
  on this machine (see ../env.txt). This script re-implements the *single-layer*
  version of the same greedy objective with plain lists, so the mechanism can be
  exercised and the token-vs-time blind spot can be quantified.
- It is NOT a benchmark of DeepInfer. It is an algorithmic reproduction with
  synthetic, fixed-seed inputs.

Run: python3 run.py
"""

import math
import random
import time

SEED = 7
E = 32          # logical experts
R = 8           # redundant physical experts
P = E + R       # physical experts
RANKS = 5
LOCAL = P // RANKS  # 8 physical experts per rank
STEPS = 10

random.seed(SEED)


def make_tokens():
    # Zipf-like popularity plus per-step log-normal noise.
    base = [1.0 / (i + 1) ** 1.15 for i in range(E)]
    out = []
    for _ in range(STEPS):
        row = []
        for e in range(E):
            noise = math.exp(random.gauss(0.0, 0.30))
            row.append(max(1, int(base[e] * noise * 100000)))
        out.append(row)
    return out


TOKENS = make_tokens()


def allocate_replicas():
    """Greedy replica allocation: minimize sum_s max_e tokens[s][e]/count[e]."""
    counts = [1] * E
    for _ in range(R):
        best_e, best_score = None, float("inf")
        for e in range(E):
            counts[e] += 1
            score = sum(max(TOKENS[s][j] / counts[j] for j in range(E)) for s in range(STEPS))
            counts[e] -= 1
            if score < best_score:
                best_e, best_score = e, score
        counts[best_e] += 1
    return counts


COUNTS = allocate_replicas()


def physical_list():
    """Initial layout: logical experts in order, then replicas round-robin."""
    pm = list(range(E))
    for r in range(R):
        pm.append(r % E)
    return pm


def load_of(e):
    return [TOKENS[s][e] / COUNTS[e] for s in range(STEPS)]


def evaluate(placement, speed=None):
    speed = speed or [1.0] * RANKS
    rank_loads = []
    for r in range(RANKS):
        vec = [0.0] * STEPS
        for e in placement[r * LOCAL:(r + 1) * LOCAL]:
            lv = load_of(e)
            for s in range(STEPS):
                vec[s] += lv[s]
        rank_loads.append(vec)
    per_step_max = [max(rank_loads[r][s] / speed[r] for r in range(RANKS)) for s in range(STEPS)]
    total = sum(per_step_max)
    return {
        "sum_of_step_max": total,
        "mean_step_max": total / STEPS,
        "peak_step_max": max(per_step_max),
        "imbalance_peak_over_mean": max(per_step_max) / (total / STEPS),
    }


def place_greedy(order, speed=None, time_aware=False):
    """Batch-greedy placement: assign each physical slot to the rank that
    minimizes the sum over history steps of the per-step max rank load."""
    speed = speed or [1.0] * RANKS
    rank_loads = [[0.0] * STEPS for _ in range(RANKS)]
    occupancy = [0] * RANKS
    placement = [None] * P

    for e in order:
        lv = load_of(e)
        best_r, best_score = None, float("inf")
        for r in range(RANKS):
            if occupancy[r] >= LOCAL:
                continue
            # Candidate per-step max after putting e on rank r.
            score = 0.0
            for s in range(STEPS):
                mx = 0.0
                for k in range(RANKS):
                    v = rank_loads[k][s] + (lv[s] if k == r else 0.0)
                    if time_aware:
                        v /= speed[k]
                    if v > mx:
                        mx = v
                score += mx
            if score < best_score:
                best_r, best_score = r, score
        placement[best_r * LOCAL + occupancy[best_r]] = e
        occupancy[best_r] += 1
        for s in range(STEPS):
            rank_loads[best_r][s] += lv[s]
    return placement


def main():
    t0 = time.perf_counter()
    print(f"seed={SEED} logical={E} redundant={R} physical={P} ranks={RANKS} local={LOCAL} steps={STEPS}")
    print("replica counts:", COUNTS)
    assert sum(COUNTS) == P

    initial = physical_list()
    order = sorted(initial, key=lambda e: -sum(load_of(e)))
    rebalanced = place_greedy(order)
    rebalanced2 = place_greedy(order)
    print("deterministic:", rebalanced == rebalanced2)

    a = evaluate(initial)
    b = evaluate(rebalanced)
    print("initial   :", {k: round(v, 3) for k, v in a.items()})
    print("rebalanced:", {k: round(v, 3) for k, v in b.items()})
    print("sum_of_step_max improvement: %.2f%%" % (100 * (a["sum_of_step_max"] - b["sum_of_step_max"]) / a["sum_of_step_max"]))

    # The blind spot: one rank is 35% slower, but EPLB only counts tokens.
    speed = [1.0, 1.0, 0.65, 1.0, 1.0]
    token_balanced_time = evaluate(rebalanced, speed)
    time_aware = place_greedy(order, speed, time_aware=True)
    time_aware_time = evaluate(time_aware, speed)
    print("slow-rank id=2 speed=0.65")
    print("token-balanced (time):", {k: round(v, 3) for k, v in token_balanced_time.items()})
    print("time-aware     (time):", {k: round(v, 3) for k, v in time_aware_time.items()})
    print("slow-rank penalty recovery: %.2f%%" % (
        100 * (token_balanced_time["sum_of_step_max"] - time_aware_time["sum_of_step_max"])
        / token_balanced_time["sum_of_step_max"]
    ))

    # Show that the same token load can look balanced while wall-clock is not.
    print("token-balanced rank load per step (first 3 steps):")
    for r in range(RANKS):
        vec = [sum(load_of(e)[s] for e in rebalanced[r * LOCAL:(r + 1) * LOCAL]) for s in range(3)]
        print(f"  rank {r}: " + ", ".join(f"{v:.0f}" for v in vec) + f"  speed={speed[r]:.2f}")

    print(f"elapsed={time.perf_counter()-t0:.4f}s exit=0")


if __name__ == "__main__":
    main()
