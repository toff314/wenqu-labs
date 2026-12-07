"""lab-04: 从 n-gram 采样——困惑度更低，生成却更可能是"背书"。

训练 1~4 阶模型，各生成 60 句，统计：
  - 生成文本中 4-gram 出现在训练集里的比例（记忆率）
  - 与训练集的最长逐字重合长度
  - distinct-4（生成内部的多样性）
运行：python3 run.py 2>&1 | tee out.log
"""
import math
import random
import re
import time
from collections import Counter, defaultdict

SEED = 13
TOKEN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?|[.,!?;]")
ALPHA = 1.0
DISCOUNT = 0.75
N_SAMPLES = 60
MAX_LEN = 25


def load_sentences(path):
    raw = open(path, encoding="utf-8").read()
    body = raw.split("*** START OF THE PROJECT GUTENBERG EBOOK")[1]
    body = body.split("*** END OF THE PROJECT GUTENBERG EBOOK")[0].lower()
    body = re.sub(r"\s+", " ", body)
    out = []
    for s in re.split(r"(?<=[.!?])\s+", body):
        toks = TOKEN_RE.findall(s)
        if 3 <= len(toks) <= 60:
            out.append(toks)
    return out


class NGramLM:
    def __init__(self, n):
        self.n = n
        self.counts = [defaultdict(Counter) for _ in range(n + 1)]
        self.totals = [Counter() for _ in range(n + 1)]
        self.vocab = set()

    def train(self, sentences):
        for sent in sentences:
            toks = ["<s>"] * (self.n - 1) + sent + ["</s>"]
            self.vocab.update(toks)
            for i in range(self.n - 1, len(toks)):
                for order in range(1, self.n + 1):
                    ctx, w = tuple(toks[i - order + 1:i]), toks[i]
                    self.counts[order][ctx][w] += 1
                    self.totals[order][ctx] += 1
        self.V = len(self.vocab)
        self.uni_total = sum(self.counts[1][()].values())
        self.uni_items = list(self.counts[1][()].items())
        self.uni_items.sort(key=lambda kv: -kv[1])

    def unigram_prob(self, w):
        c = self.counts[1][()].get(w, 0)
        return (c + ALPHA) / (self.uni_total + ALPHA * self.V)

    def prob(self, w, ctx):
        p = self.unigram_prob(w)
        for order in range(2, self.n + 1):
            ctx_o = tuple(ctx[-(order - 1):])
            total = self.totals[order][ctx_o]
            if total == 0:
                continue
            c = self.counts[order][ctx_o].get(w, 0)
            n_types = len(self.counts[order][ctx_o])
            p = max(c - DISCOUNT, 0) / total + (DISCOUNT * n_types / total) * p
        return p

    def candidates(self, ctx):
        if self.n == 1:
            return [w for w, _ in self.uni_items]
        cand = set()
        for order in range(2, self.n + 1):
            cand |= set(self.counts[order][tuple(ctx[-(order - 1):])].keys())
        cand |= set(w for w, _ in self.uni_items[:300])
        cand.add("</s>")
        return sorted(cand)          # 排序保证跨进程可复现（字符串哈希随机化）

    def sample(self, rng):
        ctx, out = ["<s>"] * (self.n - 1), []
        for _ in range(MAX_LEN):
            cand = self.candidates(ctx)
            pairs = [(w, self.prob(w, ctx)) for w in cand]
            mass = sum(p for _, p in pairs)
            if rng.random() < mass:
                x, acc = rng.random() * mass, 0.0
                word = pairs[-1][0]
                for w, p in pairs:
                    acc += p
                    if x <= acc:
                        word = w
                        break
            else:
                # 尾巴：所有未在候选集里的词共享 unigram 回退概率
                tail = [(w, self.unigram_prob(w)) for w, _ in self.uni_items if w not in set(cand)]
                total = sum(p for _, p in tail)
                x, acc = rng.random() * total, 0.0
                word = tail[-1][0]
                for w, p in tail:
                    acc += p
                    if x <= acc:
                        word = w
                        break
            if word == "</s>":
                break
            out.append(word)
            ctx = (ctx + [word])[-(self.n - 1):]
        return out


def ngrams(toks, k):
    return [tuple(toks[i:i + k]) for i in range(len(toks) - k + 1)]


t0 = time.time()
base = __file__.rsplit("/", 2)[0]
sents = load_sentences(base + "/data/pride_and_prejudice.txt")
random.seed(SEED)
random.shuffle(sents)
cut = int(len(sents) * 0.9)
train, test = sents[:cut], sents[cut:]

train_ngrams = {k: set() for k in range(1, 9)}
for s in train:
    for k in range(1, 9):
        train_ngrams[k].update(ngrams(["<s>"] * (k - 1) + s + ["</s>"], k))

print(f"[corpus] train_sentences={len(train)} test_sentences={len(test)}")
print(f"[setup] samples_per_model={N_SAMPLES} max_len={MAX_LEN} seed={SEED}")

models = {f"{n}-gram": NGramLM(n) for n in [1, 2, 3, 4]}
for m in models.values():
    m.train(train)

print("\n== 1. 困惑度（测试集，来自同一套计数）与采样结果 ==")
print(f"{'model':>7s} {'test_PPL':>9s} {'memorized_4g':>13s} {'copy>=6':>8s} {'copy>=8':>8s} {'max_copy':>9s}")
samples = {}
for name, m in models.items():
    logp, n_tok = 0.0, 0
    for s in test:
        toks = ["<s>"] * (m.n - 1) + s + ["</s>"]
        for i in range(m.n - 1, len(toks)):
            logp += math.log(m.prob(toks[i], toks[:i]))
            n_tok += 1
    ppl = 2 ** (-logp / n_tok / math.log(2))

    rng = random.Random(SEED)
    gen = [m.sample(rng) for _ in range(N_SAMPLES)]
    gen = [g for g in gen if g]
    all_4g = [g4 for s in gen for g4 in ngrams(s, 4)]
    memorized = sum(1 for g4 in all_4g if g4 in train_ngrams[4]) / max(1, len(all_4g))
    distinct = len(set(all_4g)) / max(1, len(all_4g))
    longest, per_sent, copy6, copy8 = 0, [], 0, 0
    for s in gen:
        best = 0
        for start in range(len(s)):
            for L in range(1, min(8, len(s) - start) + 1):
                if tuple(s[start:start + L]) in train_ngrams.get(L, set()):
                    best = max(best, L)
        longest = max(longest, best)
        per_sent.append(best)
        copy6 += best >= 6
        copy8 += best >= 8
    samples[name] = gen
    print(f"{name:>7s} {ppl:9.1f} {memorized:13.1%} {copy6 / len(gen):8.1%} "
          f"{copy8 / len(gen):8.1%} {longest:9d}")

print("\n== 2. 每个模型抽 5 句看看 ==")
for name, gen in samples.items():
    print(f"[{name}]")
    for s in gen[:5]:
        print("  " + " ".join(s))

print(f"\n[done] elapsed={time.time() - t0:.2f}s exit=0")
