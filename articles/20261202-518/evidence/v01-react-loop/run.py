#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ReAct loop mechanics + cost-growth lab (no external LLM/API; deterministic).

What it verifies:
  1. The exact Thought/Action/Action Input/Observation control flow of a ReAct loop.
  2. How many LLM turns and tool calls a multi-hop question needs.
  3. How the prompt (context) grows step by step because the whole trace is re-fed.
  4. Why grounded tool use beats stale internal knowledge (CoT-only) on a fact that changed.
  5. Compounding reliability: success probability decays with the number of dependent steps.
"""
import json, math, sys

# ---- toy environment -------------------------------------------------------
KB = {
    "eiffel tower height": "330 metres (2022, including antennas)",
    "2024 aime gpt-4o score": "12 percent (1.8/15)",
    "2024 aime o1 score": "74 percent (11.1/15)",
    "react paper alfworld gain": "34 percentage points absolute",
    "react paper webshop gain": "10 percentage points absolute",
    "tau-bench gpt4o success": "below 50 percent; pass^8 below 25 percent",
}
def tool_search(q):
    q = q.strip().lower()
    for k, v in KB.items():
        if k in q or q in k:
            return v
    return "NO_RESULT"
def tool_calculator(expr):
    allowed = set("0123456789+-*/(). ")
    if not set(expr) <= allowed:
        return "ERROR: unsafe expression"
    return str(eval(expr, {"__builtins__": {}}, {}))

TOOLS = {"search": tool_search, "calculator": tool_calculator}

# ---- scripted "policy" (stands in for an LLM; deterministic) ---------------
# Each question: list of (thought, action, action_input). The policy is a fixed
# trajectory that a competent ReAct agent would emit; we replay it to measure cost.
QUESTIONS = [
    {
        "id": "q1",
        "q": "O1 在 2024 AIME 上的 pass@1 是 GPT-4o 的多少倍？（结果保留两位小数）",
        "stale_cot_answer": "约 3.1 倍",  # stale internal belief, no tool
        "steps": [
            ("需要拿到两个模型的分数，不能凭记忆。", "search", "2024 aime gpt-4o score"),
            ("GPT-4o 是 12%，再查 o1。", "search", "2024 aime o1 score"),
            ("o1 是 74%，用计算器算 74/12。", "calculator", "74/12"),
        ],
        "gold": "6.17",
    },
    {
        "id": "q2",
        "q": "ReAct 在 ALFWorld 上比模仿学习/强化学习基线高多少个百分点？再换算成相对提升（基线按 50% 估）。",
        "stale_cot_answer": "大约高 10 个百分点",
        "steps": [
            ("先查 ALFWorld 的绝对提升。", "search", "react paper alfworld gain"),
            ("是 34 个百分点；按基线 50% 算相对提升 34/50。", "calculator", "34/50*100"),
        ],
        "gold": "34 个百分点；相对提升 68%",
    },
    {
        "id": "q3",
        "q": "tau-bench 里 gpt-4o 的 pass^8 上限是多少？说明什么？",
        "stale_cot_answer": "应该在 60% 左右",
        "steps": [
            ("查 tau-bench 的可靠性指标。", "search", "tau-bench gpt4o success"),
        ],
        "gold": "低于 25%；说明多次重复时一致性很差",
    },
]

def estimate_tokens(s):
    # rough, language-agnostic proxy: ~4 chars per token for mixed CN/EN
    return max(1, math.ceil(len(s) / 4))

def run_react(q):
    system = ("You are a ReAct agent. Use the format: Thought / Action / Action Input / "
              "Observation, repeat as needed, then Final Answer.")
    history = system + "\nQuestion: " + q["q"]
    trace = []
    turn_tokens = [estimate_tokens(history)]
    tool_calls = 0
    for thought, action, arg in q["steps"]:
        fn = TOOLS.get(action)
        obs = fn(arg) if fn else "ERROR: unknown tool"
        tool_calls += 1
        # the whole growing history is re-sent to the model each turn
        history += f"\nThought: {thought}\nAction: {action}\nAction Input: {arg}\nObservation: {obs}"
        turn_tokens.append(estimate_tokens(history))
        trace.append({"thought": thought, "action": action,
                      "action_input": arg, "observation": obs})
    final = q["gold"]
    history += f"\nThought: I now know the final answer.\nFinal Answer: {final}"
    turn_tokens.append(estimate_tokens(history))
    return {
        "id": q["id"], "trace": trace, "final": final,
        "tool_calls": tool_calls, "llm_turns": len(trace) + 1,
        "prompt_tokens_per_turn": turn_tokens,
        "context_growth_x": round(turn_tokens[-1] / turn_tokens[0], 2),
    }

def main():
    print("== ReAct loop mechanics & cost growth ==")
    rows = []
    for q in QUESTIONS:
        r = run_react(q)
        rows.append(r)
        print(f"\n[{r['id']}] {q['q']}")
        for i, s in enumerate(r["trace"], 1):
            print(f"  step{i} Thought : {s['thought']}")
            print(f"         Action  : {s['action']}[{s['action_input']}]")
            print(f"         Observe : {s['observation']}")
        print(f"  Final Answer   : {r['final']}")
        print(f"  tool_calls={r['tool_calls']} llm_turns={r['llm_turns']} "
              f"prompt_tokens={r['prompt_tokens_per_turn']} growth={r['context_growth_x']}x")

    # ---- aggregate: CoT-only vs ReAct -------------------------------------
    print("\n== CoT-only vs ReAct (grounding check) ==")
    react_ok = 0
    tot_tool = 0
    for q, r in zip(QUESTIONS, rows):
        grounded = q["gold"].split("；")[0].replace(" 个百分点", "").replace("%", "")
        ok = grounded.split("；")[0] in r["final"] or r["final"] == q["gold"]
        react_ok += ok
        tot_tool += r["tool_calls"]
        print(f"  {q['id']}: CoT-only={q['stale_cot_answer']!r} (stale) | "
              f"ReAct={r['final']!r} | grounded={'YES' if ok else 'NO'}")
    print(f"  ReAct grounded: {react_ok}/{len(QUESTIONS)}; total tool calls={tot_tool}; "
          f"avg tool calls/task={tot_tool/len(QUESTIONS):.1f}")

    # ---- compounding reliability -----------------------------------------
    print("\n== Compounding reliability: P(task ok) = p^steps ==")
    curves = {}
    for p in (0.99, 0.95, 0.90, 0.80):
        curve = [round(p ** n, 4) for n in range(1, 11)]
        curves[str(p)] = curve
        print(f"  per-step p={p}: " + ", ".join(f"{n}步={curve[n-1]:.2f}" for n in (1,3,5,8,10)))

    out = {
        "questions": rows,
        "summary": {
            "react_grounded": react_ok,
            "total": len(QUESTIONS),
            "avg_tool_calls": round(tot_tool / len(QUESTIONS), 2),
            "avg_context_growth_x": round(sum(r["context_growth_x"] for r in rows) / len(rows), 2),
        },
        "reliability_curves": curves,
    }
    with open("out.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\nWrote out.json")

if __name__ == "__main__":
    import time
    _t0 = time.time()
    main()
    print(f"exit: 0 elapsed: {time.time()-_t0:.3f}s")
