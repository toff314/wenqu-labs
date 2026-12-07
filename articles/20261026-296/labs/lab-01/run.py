"""lab-01: 复现香农游戏（字符级）——上下文越长，猜下一个字符越少被纠正。

语料：Pride and Prejudice（Project Gutenberg #1342，公有领域）。
做法：用前 60,000 个字符训练字符级回退模型，在随后 20,000 个字符上"猜下一个字符"。
      猜对记命中（香农原文里画短横线），猜错则被告知正确字符（原文里写出该字符）。
运行：python3 run.py 2>&1 | tee out.log
"""
import math
import re
import time
from collections import Counter, defaultdict

TRAIN_CHARS = 60_000
TEST_CHARS = 20_000
MAX_ORDER = 8


def load_body(path):
    raw = open(path, encoding="utf-8").read()
    body = raw.split("*** START OF THE PROJECT GUTENBERG EBOOK")[1]
    body = body.split("*** END OF THE PROJECT GUTENBERG EBOOK")[0]
    body = body.lower()
    body = re.sub(r"[^a-z .,;:!?'\n-]", " ", body)
    body = re.sub(r"\s+", " ", body)
    # 跳过 Gutenberg 封面/插图说明，从正文第一句开始
    i = body.find("it is a truth universally acknowledged")
    return body[i if i > 0 else 0:].strip()


class CharNGram:
    """字符级 n-gram 计数表。"""

    def __init__(self, max_order, alpha=0.2):
        self.max_order = max_order
        self.alpha = alpha
        self.counts = [defaultdict(Counter) for _ in range(max_order + 1)]
        self.totals = [Counter() for _ in range(max_order + 1)]
        self.vocab = set()

    def train(self, text):
        for i, ch in enumerate(text):
            self.vocab.add(ch)
            for k in range(self.max_order + 1):
                ctx = text[max(0, i - k):i]
                self.counts[k][ctx][ch] += 1
                self.totals[k][ctx] += 1
        self.V = len(self.vocab)

    def order_prob(self, k, ch, ctx):
        ctx = ctx[-k:] if k else ""
        c = self.counts[k][ctx].get(ch, 0)
        return (c + self.alpha) / (self.totals[k][ctx] + self.alpha * self.V)

    def prob_conf(self, ch, ctx, max_k, d=5.0):
        """按上下文计数决定插值权重：见过的上下文才敢用高阶。"""
        p = self.order_prob(0, ch, "")
        for k in range(1, min(max_k, self.max_order) + 1):
            ctxk = ctx[-k:]
            c = self.totals[k][ctxk]
            lam = c / (c + d)          # 计数越多，越信任这一阶
            p = (1 - lam) * p + lam * self.order_prob(k, ch, ctxk)
        return p

    def prob_fixed(self, ch, ctx, max_k, lam=0.75):
        """固定 λ 的线性插值（对照用）：每一阶都同样信任。"""
        p = self.order_prob(0, ch, "")
        for k in range(1, min(max_k, self.max_order) + 1):
            p = (1 - lam) * p + lam * self.order_prob(k, ch, ctx)
        return p

    def predict(self, ctx, k):
        """最长可用上下文回退：用 <=k 阶中最后一个见过的上下文预测。"""
        for order in range(min(k, self.max_order), -1, -1):
            c = self.counts[order].get(ctx[-order:] if order else "")
            if c:
                return c.most_common(1)[0][0]
        return " "


def hit_rate(model, text, test_start, k):
    hits = 0
    by_class = {"空格": [0, 0], "字母": [0, 0], "标点": [0, 0]}
    for i in range(test_start, test_start + len(text)):
        guess = model.predict(TEXT[max(0, i - k):i], k)
        truth = TEXT[i]
        ok = guess == truth
        hits += ok
        cls = "空格" if truth == " " else ("字母" if truth.isalpha() else "标点")
        by_class[cls][0] += ok
        by_class[cls][1] += 1
    return hits / len(text), by_class


def shannon_strip(model, start, length, k):
    """香农原文的记法：猜对写 '-'，猜错写出正确字符。"""
    orig, marks = [], []
    for i in range(start, start + length):
        guess = model.predict(TEXT[max(0, i - k):i], k)
        truth = TEXT[i]
        orig.append(truth)
        marks.append("-" if guess == truth else truth)
    return "".join(orig), "".join(marks)


t0 = time.time()
base = __file__.rsplit("/", 2)[0]
TEXT = load_body(base + "/data/pride_and_prejudice.txt")
train = TEXT[:TRAIN_CHARS]
test = TEXT[TRAIN_CHARS:TRAIN_CHARS + TEST_CHARS]
print(f"[corpus] total_chars={len(TEXT)} train={len(train)} test={len(test)}")

model = CharNGram(MAX_ORDER)
model.train(train)
print(f"[model] vocab={model.V} max_order={MAX_ORDER} alpha=0.2 confidence_d=5")

print("\n== 1. 猜中率与信息量随上下文长度的变化（字符级） ==")
print(f"{'context':>8s} {'hit_rate':>9s} {'bits/char':>10s} {'perplexity':>11s}")
for k in [0, 1, 2, 3, 4, 5, 6, 8]:
    rate, _ = hit_rate(model, test, TRAIN_CHARS, k)
    logp = sum(math.log2(model.prob_conf(test[i],
                                         TEXT[max(0, TRAIN_CHARS + i - k):TRAIN_CHARS + i], k))
               for i in range(len(test)))
    bits = -logp / len(test)
    print(f"{k:8d} {rate:9.1%} {bits:10.2f} {2 ** bits:11.1f}")

print("\n== 2. 六个字符上下文下按字符类别拆分 ==")
rate6, by_class = hit_rate(model, test, TRAIN_CHARS, 6)
for name, (hit, total) in by_class.items():
    print(f"{name}: {hit}/{total} = {hit / total:.1%}")

print("\n== 3. 香农原文式记录（k=3，取测试段 110 个字符） ==")
orig, marks = shannon_strip(model, TRAIN_CHARS, 110, 3)
print("原文: " + orig)
print("猜  : " + marks)

print("\n== 4. 踩坑对照：固定 λ 的高阶插值会反噬 ==")
print(f"{'context':>8s} {'fixed_lambda':>13s} {'confidence':>11s}")
for k in [3, 4, 5, 6, 8]:
    lf = sum(math.log2(model.prob_fixed(test[i],
                                       TEXT[max(0, TRAIN_CHARS + i - k):TRAIN_CHARS + i], k))
             for i in range(len(test)))
    lc = sum(math.log2(model.prob_conf(test[i],
                                      TEXT[max(0, TRAIN_CHARS + i - k):TRAIN_CHARS + i], k))
             for i in range(len(test)))
    print(f"{k:8d} {-lf / len(test):13.2f} {-lc / len(test):11.2f}")

print(f"\n[done] elapsed={time.time() - t0:.2f}s exit=0")
