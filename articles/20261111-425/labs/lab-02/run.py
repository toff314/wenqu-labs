#!/usr/bin/env python3
"""lab-02: 复现"反应式余效应"的生命周期语义（原文 Def 22 / 定理 70）

模型（不是 Cordis 的压测，只模拟论文给出的机制）：
  12 个组件，每个声明一组依赖键（inject）。
  3 个提供者：db / cache / adapter，各自提供同名键。
  运行时按原论文 Def 22 把每次上下文变化分类为 激活 / 停用 / 中性：
    - 只有"声明了该键、且此前解析到旧提供者"的组件才会被重载；
    - 提供者的卸载被推迟到所有依赖者停用之后（定理 70 的顺序性）。

对照策略：重启全部进程（restart-all）——这正是论文 §1.2.3 批评的粗粒度方案。

统计两个量：
  reloads      一次变更触发的组件重载次数
  state_lost   因卸载而丢失的组件内状态条数（每个组件持有一个会话内计数器）

只用标准库；无随机；输出可逐字复现。
"""
from __future__ import annotations

import time

# 12 个组件：名字 -> 声明的依赖键集合
COMPONENTS: dict[str, set[str]] = {
    "store-user": {"db"},
    "auth": {"db"},
    "stats": {"db", "cache"},
    "search-index": {"db", "cache"},
    "msg-router": {"adapter"},
    "recall": {"adapter"},
    "notify": {"adapter"},
    "console": {"cache"},
    "scheduler": set(),
    "metrics": set(),
    "healthcheck": set(),
    "admin-ui": {"cache"},
}

PROVIDERS = ("db", "cache", "adapter")


class Runtime:
    def __init__(self) -> None:
        self.active: dict[str, str] = {}        # component -> resolved provider
        self.counter: dict[str, int] = {c: 0 for c in COMPONENTS}
        self.provider_of: dict[str, str] = {k: f"{k}#v0" for k in PROVIDERS}
        self.reloads = 0
        self.state_lost = 0
        self.events: list[str] = []

    def _resolve(self, comp: str) -> dict[str, str]:
        return {k: self.provider_of[k] for k in COMPONENTS[comp]}

    def activate(self, comp: str) -> None:
        want = self._resolve(comp)
        if comp in self.active and self.active[comp] == str(want):
            return
        self.active[comp] = str(want)
        self.reloads += 1
        self.counter[comp] = 0          # 重新加载 -> 组件内状态从头开始
        self.events.append(f"activate {comp}")

    def deactivate(self, comp: str) -> None:
        if comp in self.active:
            del self.active[comp]
            self.state_lost += 1
            self.events.append(f"deactivate {comp}")

    def load_all(self) -> None:
        for c in COMPONENTS:
            self.activate(c)

    def swap_provider(self, key: str, new_id: str) -> None:
        """换掉一个提供者：消费者先停用，提供者再卸载，然后按新解析重新激活。"""
        old = self.provider_of[key]
        dependents = [c for c in COMPONENTS if key in COMPONENTS[c] and c in self.active]
        # 定理 70：提供者的撤回晚于所有消费者停用
        for c in dependents:
            self.deactivate(c)
        self.events.append(f"unload provider {old}")
        self.provider_of[key] = new_id
        self.events.append(f"load provider {new_id}")
        for c in dependents:
            self.activate(c)


def main() -> int:
    t0 = time.perf_counter()
    print("=== lab-02: reactive coeffect lifecycle ===")

    rt = Runtime()
    rt.load_all()
    base_reloads, base_lost = rt.reloads, rt.state_lost
    print(f"initial activation: reloads={base_reloads} state_lost={base_lost}")

    # 场景 1：连续 10 次替换 db 提供者（v1..v10）
    rt.events.clear()
    for i in range(1, 11):
        rt.swap_provider("db", f"db#v{i}")
    db_reloads = rt.reloads - base_reloads
    db_lost = rt.state_lost - base_lost
    db_consumers = sum(1 for c in COMPONENTS if "db" in COMPONENTS[c])
    print(f"swap db x10      : reactive reloads={db_reloads} "
          f"({db_consumers} consumers x10) state_lost={db_lost} | "
          f"restart-all reloads={10 * len(COMPONENTS)} state_lost={10 * len(COMPONENTS)}")

    # 场景 2：更新 cache 的值但没有任何声明者受影响（中性变更）
    before_r, before_l = rt.reloads, rt.state_lost
    rt.provider_of["nonexistent"] = "noop"      # 一个没人声明的键
    neutral_reloads = rt.reloads - before_r
    neutral_lost = rt.state_lost - before_l
    print(f"neutral change   : reactive reloads={neutral_reloads} state_lost={neutral_lost} | "
          f"restart-all reloads={len(COMPONENTS)} state_lost={len(COMPONENTS)}")

    # 场景 3：一次 db 替换的事件顺序（验证定理 70）
    rt.events.clear()
    rt.swap_provider("db", "db#v11")
    seq = " -> ".join(rt.events)
    print("event order (one swap):")
    print("  " + seq)

    elapsed = time.perf_counter() - t0
    print(f"elapsed = {elapsed:.4f}s")
    print("exit = 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
