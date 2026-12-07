#!/usr/bin/env python3
"""Reproduce the ordering of the LCFS block in csrc/engine/scheduler.hpp.

The C++ loop sorts `running` by output_len descending, schedules from the tail
(shortest output first), and preempts from the head (longest output first) when
KV blocks are short. This script uses the same comparator and loop on a toy set.

Run: python3 run.py
"""

import time

SEQS = [
    ("s0", 5), ("s1", 8), ("s2", 12), ("s3", 20), ("s4", 30),
    ("s5", 42), ("s6", 55), ("s7", 70), ("s8", 90), ("s9", 120),
]
MAX_SEQS = 6


def main():
    t0 = time.perf_counter()
    running = sorted(SEQS, key=lambda x: x[1], reverse=True)
    print("running sorted by output_len desc:", [x[0] for x in running])
    print("output_len desc:", [x[1] for x in running])

    scheduled, preempted = [], []
    l, r = 0, len(running)
    while l < r and len(scheduled) < MAX_SEQS:
        seq = running[r - 1]
        # Simulate "not enough slots for everyone": preempt the longest
        # (head) until the remaining candidates fit the remaining slots.
        while (r - l) > (MAX_SEQS - len(scheduled)):
            preempted.append(running[l][0])
            l += 1
        scheduled.append(seq[0])
        r -= 1

    print("scheduled (shortest first):", scheduled)
    print("preempted (longest first):", preempted)
    print("scheduled output lens:", [dict(SEQS)[x] for x in scheduled])
    assert scheduled == ["s0", "s1", "s2", "s3", "s4", "s5"]
    assert preempted[:2] == ["s9", "s8"] or preempted == []

    print(f"elapsed={time.perf_counter()-t0:.4f}s exit=0")


if __name__ == "__main__":
    main()
