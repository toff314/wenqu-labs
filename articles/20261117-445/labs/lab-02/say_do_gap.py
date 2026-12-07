#!/usr/bin/env python3
"""lab-02 态度 / 意图 / 行为三题并列时，各自会给出什么数字。

固定种子，1000 个模拟受访者。潜变量 c = 对 AI 的担忧程度。
- 态度题：5 级 Likert（1-5），带默认同意倾向（acquiescence +0.90）
- 意图题：「你打算为适应 AI 做点什么吗？」是/否
- 行为题：「过去 30 天，你是否真的做过一件具体的事？」是/否

注意：这是机制演示，不是真实人群参数。
运行：python3 say_do_gap.py
"""
import math
import random

random.seed(20261114)
N = 1000


def sigmoid(x: float) -> float:
    return 1 / (1 + math.exp(-x))


rows = []
for _ in range(N):
    c = random.betavariate(2, 2)                     # 担忧潜变量，均值 0.5
    likert = 1 + 4 * c + 0.90 + random.gauss(0, 0.40)  # 态度：带同意倾向
    likert = min(5, max(1, round(likert)))
    p_intent = sigmoid(2.2 * (c - 0.35))             # 意图：说得比做得多
    intent = random.random() < p_intent
    p_action = sigmoid(2.4 * (c - 0.78))             # 行为：门槛更高
    action = random.random() < p_action
    rows.append((c, likert, intent, action))

n = len(rows)
att_high = sum(1 for _, l, _, _ in rows if l >= 4) / n
intent_yes = sum(1 for _, _, i, _ in rows if i) / n
action_yes = sum(1 for _, _, _, a in rows if a) / n

# 用「态度 >= 4」预测「真的做了」的命中率
pred = [(l >= 4) for _, l, _, _ in rows]
hit = sum(1 for (_, l, _, a), p in zip(rows, pred) if p and a)
precision = hit / sum(pred) if sum(pred) else 0
recall = hit / sum(1 for *_, a in rows if a) if sum(1 for *_, a in rows if a) else 0

p_action_given_high = hit / sum(pred) if sum(pred) else 0
low = [(a) for (_, l, _, a), p in zip(rows, pred) if not p]
p_action_given_low = sum(low) / len(low) if low else 0

print(f"n = {n}（固定种子 20261114，机制演示，非真实人群）")
print(f"态度题：回答 4/5（比较担心或非常担心）      = {att_high:6.1%}")
print(f"意图题：回答「打算做点什么」                = {intent_yes:6.1%}")
print(f"行为题：回答「过去 30 天真的做过」          = {action_yes:6.1%}")
print()
print(f"用态度高分预测真实行动：precision = {precision:.1%}, recall = {recall:.1%}")
print(f"P(真的做了 | 态度高分) = {p_action_given_high:.1%}")
print(f"P(真的做了 | 态度低分) = {p_action_given_low:.1%}")
print()
print(f"[gap] 说担心 - 真行动 = {att_high - action_yes:+.1%}")
print(f"[ratio] 说担心 / 真行动 = {att_high / action_yes:.2f}x")
