"""lab-03: 困惑度的三个"不可比"——分词单位、训练/测试、词表大小。

同一个语料、同一个切分，只改变度量口径，PPL 可以从 5 变到 400。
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
    def __init__(self, n, closed_vocab=None):
        self.n = n
        self.closed_vocab = closed_vocab
        self.counts = [defaultdict(Counter) for _ in range(n + 1)]
        self.totals = [Counter() for _ in range(n + 1)]
        self.vocab = set()

    def _map(self, tok):
        if self.closed_vocab is not None and tok not in self.closed_vocab:
            return "<unk>"
        return tok

    def train(self, sentences, closed_vocab=None):
        self.closed_vocab = closed_vocab
        for sent in sentences:
            toks = ["<s>"] * (self.n - 1) + [self._map(t) for t in sent] + ["</s>"]
            self.vocab.update(toks)
            for i in range(self.n - 1, len(toks)):
                for order in range(1, self.n + 1):
                    ctx, w = tuple(toks[i - order + 1:i]), toks[i]
                    self.counts[order][ctx][w] += 1
                    self.totals[order][ctx] += 1
        self.V = len(self.vocab)
        self.uni_total = sum(self.counts[1][()].values())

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

    def score_ppl(self, sentences):
        logp, n_tok = 0.0, 0
        for sent in sentences:
            toks = ["<s>"] * (self.n - 1) + [self._map(t) for t in sent] + ["</s>"]
            for i in range(self.n - 1, len(toks)):
                logp += math.log(self.prob(toks[i], toks[:i]))
                n_tok += 1
        bits = -logp / n_tok / math.log(2)
        return bits, 2 ** bits, n_tok


class CharLM:
    def __init__(self, max_order=6, alpha=0.2, d=5.0):
        self.max_order, self.alpha, self.d = max_order, alpha, d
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

    def prob(self, ch, ctx):
        p = self.order_prob(0, ch, "")
        for k in range(1, self.max_order + 1):
            ctxk = ctx[-k:]
            c = self.totals[k][ctxk]
            lam = c / (c + self.d)
            p = (1 - lam) * p + lam * self.order_prob(k, ch, ctxk)
        return p

    def score(self, text):
        logp = sum(math.log2(self.prob(text[i], text[max(0, i - self.max_order):i]))
                   for i in range(len(text)))
        bits = -logp / len(text)
        return bits, 2 ** bits


t0 = time.time()
base = __file__.rsplit("/", 2)[0]
sents = load_sentences(base + "/data/pride_and_prejudice.txt")
random.seed(SEED)
random.shuffle(sents)
cut = int(len(sents) * 0.9)
train, test = sents[:cut], sents[cut:]
train_text = " ".join(" ".join(s) for s in train)
test_text = " ".join(" ".join(s) for s in test)
n_words = sum(len(s) + 1 for s in test)
chars_per_word = (len(test_text) + len(test) - 1) / n_words
print(f"[corpus] train_sentences={len(train)} test_sentences={len(test)}")
print(f"[unit] test_words={n_words} test_chars={len(test_text)} chars/word={chars_per_word:.2f}")

print("\n== 1. 字符级 vs 词级：谁的 PPL 更小？ ==")
char_lm = CharLM()
char_lm.train(train_text)
cb, cp = char_lm.score(test_text)
word_lm = NGramLM(3)
word_lm.train(train)
wb, wp, _ = word_lm.score_ppl(test)
print(f"{'单位':>6s} {'PPL':>8s} {'bits/单位':>10s} {'bits/词':>9s}")
print(f"{'字符':>6s} {cp:8.2f} {cb:10.2f} {cb * chars_per_word:9.2f}")
print(f"{'词':>6s} {wp:8.2f} {wb:10.2f} {wb:9.2f}")

print("\n== 2. 同一模型在训练集与测试集上的 PPL ==")
print(f"{'model':>7s} {'train_PPL':>10s} {'test_PPL':>9s} {'test/train':>11s}")
for n in [1, 2, 3, 4]:
    m = NGramLM(n)
    m.train(train)
    _, tr, _ = m.score_ppl(train)
    _, te, _ = m.score_ppl(test)
    print(f"{n:>5d}-g {tr:10.1f} {te:9.1f} {te / tr:11.2f}x")

print("\n== 3. 词表缩小到 2000 + <unk>：PPL 会变好看，模型会变好吗？ ==")
freq = Counter(w for s in train for w in s)
closed = set([w for w, _ in freq.most_common(2000)]) | {"<s>", "</s>", "<unk>"}
for tag, vocab in [("开放词表 5779", None), ("封闭词表 2000+unk", closed)]:
    m = NGramLM(2)
    m.train(train, closed_vocab=vocab)
    b, p, _ = m.score_ppl(test)
    oov = 0 if vocab is None else sum(1 for s in test for w in s if w not in closed) / sum(len(s) for s in test)
    print(f"{tag:>16s}: V={m.V:5d} PPL={p:8.1f} bits/tok={b:5.2f} OOV率={oov:.1%}")

print(f"\n[done] elapsed={time.time() - t0:.2f}s exit=0")
