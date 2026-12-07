#!/usr/bin/env python3
"""lab-01: 复现"可逆效应"的两个机制断言

断言 A（对应原文定理 16）：一个效应序列按应用的反序回退，每个逆都遇到
它自己产生的状态，因此必然精确回到初始状态（无需任何额外条件）。

断言 B（对应原文定义 42 + 定理 43）：若两个效应的每一次变换都彼此交换
（独立性），则把它们的逆按任意置换顺序应用，仍然回到初始状态。

反例对照：若两个效应作用在同一个键上、且逆恢复的是"应用点捕获的旧值"，
则任意置换会失败，而反序（LIFO）仍然成功——这正是原论文把顺序敏感部分
交给"余效应 + 累加器"而非"独立性"的原因。

效应形式严格按原文 Def 8：e : Γ -> Γ × (Γ -> Γ)，逆在应用点返回。
只用标准库；无随机；顺序固定；输出可逐字复现。
"""
from __future__ import annotations

import itertools
import time
from typing import Callable

Store = dict[str, object]
Inverse = Callable[[Store], Store]
Effect = Callable[[Store], tuple[Store, Inverse]]
MISSING = object()


def run(effects: list[Effect], store0: Store) -> tuple[Store, list[Inverse]]:
    """按顺序应用效应，并在每个应用点收集它自己返回的逆。"""
    store = dict(store0)
    invs: list[Inverse] = []
    for e in effects:
        store, inv = e(store)
        invs.append(inv)
    return store, invs


def recover(store: Store, invs: list[Inverse]) -> Store:
    s = dict(store)
    for inv in invs:          # invs 的顺序就是"回退顺序"
        s = inv(s)
    return s


def check_all_permutations(store0: Store, effects: list[Effect]) -> tuple[int, int, list[tuple]]:
    end, invs = run(effects, store0)
    ok, total, bad = 0, 0, []
    for perm in itertools.permutations(range(len(invs))):
        s = recover(end, [invs[i] for i in perm])
        total += 1
        if s == store0:
            ok += 1
        elif len(bad) < 3:
            bad.append((perm, s))
    return ok, total, bad


# ---------- 场景 1：不同键上的独立效应 ----------
def alloc(key: str, value: object) -> Effect:
    def e(s: Store) -> tuple[Store, Inverse]:
        prev = s[key] if key in s else MISSING

        def inv(t: Store) -> Store:
            t = dict(t)
            if prev is MISSING:
                t.pop(key, None)   # 只撤回自己写入的那个键
            else:
                t[key] = prev
            return t

        s = dict(s)
        s[key] = value
        return s, inv

    return e


# ---------- 场景 2：同一个键，但每次注册带唯一标识（可交换） ----------
def register(tag: str, name: str) -> Effect:
    def e(s: Store) -> tuple[Store, Inverse]:
        prev = s.get("routes", {}).get(tag, MISSING)

        def inv(t: Store) -> Store:
            t = dict(t)
            table = dict(t.get("routes", {}))
            if prev is MISSING:
                table.pop(tag, None)   # 只撤回自己那一项
            else:
                table[tag] = prev
            t["routes"] = table
            return t

        t = dict(s)
        table = dict(t.get("routes", {}))
        table[tag] = name              # 唯一标识 -> 两次注册互不覆盖
        t["routes"] = table
        return t, inv

    return e


# ---------- 场景 3：同一个键，逆恢复"应用点捕获的旧值"（不可交换） ----------
def overwrite(key: str, value: object) -> Effect:
    def e(s: Store) -> tuple[Store, Inverse]:
        prev = s[key] if key in s else MISSING

        def inv(t: Store) -> Store:
            t = dict(t)
            if prev is MISSING:
                t.pop(key, None)
            else:
                t[key] = prev
            return t

        t = dict(s)
        t[key] = value
        return t, inv

    return e


def main() -> int:
    t0 = time.perf_counter()
    print("=== lab-01: reversible effects / independence ===")

    # A：6 个组件，各写各的键；逆的 720 种置换
    store0: Store = {}
    eff = [alloc(f"k{i}", f"v{i}") for i in range(6)]
    ok, total, bad = check_all_permutations(store0, eff)
    print(f"[A] distinct keys, 6 effects     : {ok}/{total} permutations recover")

    # B：同一 routes 键，每次注册带唯一 tag（同键但可交换）
    store0 = {"routes": {}}
    eff = [register(f"t{i}", f"handler{i}") for i in range(6)]
    ok2, total2, bad2 = check_all_permutations(store0, eff)
    print(f"[B] same key + unique tags (6)   : {ok2}/{total2} permutations recover")

    # C：同一 key，逆恢复捕获的旧值（不可交换）
    store0 = {"cfg": "init"}
    eff = [overwrite("cfg", f"v{i}") for i in range(4)]
    ok3, total3, bad3 = check_all_permutations(store0, eff)
    end, invs = run(eff, store0)
    lifo_ok = recover(end, list(reversed(invs))) == store0
    print(f"[C] same key, last-writer-wins(4): {ok3}/{total3} permutations recover; "
          f"strict LIFO recovers = {lifo_ok}")

    # D：两个组件的效应交错（不同键 -> 独立），6 个效应 720 种置换
    store0 = {}
    a = [alloc(f"a{i}", i) for i in range(3)]
    b = [alloc(f"b{i}", i) for i in range(3)]
    mixed: list[Effect] = []
    for i in range(3):
        mixed.append(a[i])
        mixed.append(b[i])
    ok4, total4, _ = check_all_permutations(store0, mixed)
    print(f"[D] interleaved A/B, 6 effects   : {ok4}/{total4} permutations recover")

    if bad:
        print("    first failing permutation (A):", bad[0])
    if bad2:
        print("    first failing permutation (B):", bad2[0])
    if bad3:
        print("    first failing permutation (C):", bad3[0][0], "->", bad3[0][1])

    elapsed = time.perf_counter() - t0
    print(f"elapsed = {elapsed:.4f}s")
    print("exit = 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
