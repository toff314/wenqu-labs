#!/usr/bin/env python3
"""Discrete-event illustration of the ZOS overlap idea.

This is NOT a DeepInfer benchmark. It uses assumed per-step times to show the
mechanism and its boundary:
- synchronous step: schedule -> forward -> sample -> post-process
- ZOS pipeline:   CPU post-process(N-1) + schedule(N+1) overlap with GPU work

Run: python3 run.py
"""

import time

F = 8.0   # forward ms
G = 1.0   # sample ms
P = 2.0   # post-process ms
S = 1.0   # schedule ms


def sync_util(cpu_work):
    gpu = F + G
    cycle = gpu + cpu_work
    return gpu / cycle, cycle


def pipeline_util(cpu_work):
    gpu = F + G
    # GPU can stay busy only while CPU work fits under GPU work.
    cycle = max(gpu, cpu_work)
    idle = max(0.0, cpu_work - gpu)
    return gpu / cycle, cycle, idle


def main():
    t0 = time.perf_counter()
    print(f"assumed: forward={F}ms sample={G}ms post={P}ms schedule={S}ms")
    cpu_work = P + S
    u, c = sync_util(cpu_work)
    print(f"synchronous: cpu_work={cpu_work}ms cycle={c}ms gpu_util={u:.1%} idle={c-(F+G):.1f}ms")
    u2, c2, idle2 = pipeline_util(cpu_work)
    print(f"pipelined  : cpu_work={cpu_work}ms cycle={c2}ms gpu_util={u2:.1%} idle={idle2:.1f}ms")

    print("\ncpu_work sweep (post+schedule):")
    print("cpu_work  sync_util  pipeline_util  pipeline_idle")
    for w in range(1, 13):
        us, _ = sync_util(w)
        up, _, idle = pipeline_util(w)
        print(f"{w:>8}  {us:>9.1%}  {up:>13.1%}  {idle:>13.1f}")

    print(f"elapsed={time.perf_counter()-t0:.4f}s exit=0")


if __name__ == "__main__":
    main()
