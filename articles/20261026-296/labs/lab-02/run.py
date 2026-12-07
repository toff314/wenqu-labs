"""lab-02: 词级 n-gram——困惑度、比特数与"猜对率"到底怎么算。

语料：Pride and Prejudice（Gutenberg #1342）。
训练/测试：句子级 90/10 切分，固定随机种子。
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
        self.uni_top = [w for w, _ in Counter(
            {w: sum(c.values()) for w, c in self.counts[1][()].items()}.items()
        ).most_common(20)] if False else []

    def unigram_prob(self, w):
        c = self.counts[1][()].get(w, 0)
        return (c + ALPHA) / (self.uni_total + ALPHA * self.V)

    def prob(self, w, ctx):
        """插值绝对折扣：每阶都从已见计数里扣掉固定折扣，留给低阶回退。"""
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

    def candidates(self, ctx, extra=20):
        """候选集 = 各阶上下文出现过的词 + 全局高频词。

        未出现在任何上下文计数里的词，概率都等于同一个回退基线，
        不可能挤进 top-k；把它们排除只是省时间，不改变 top-k 结果。
        """
        if self.n == 1:
            return [w for w, _ in self.counts[1][()].most_common(extra)]
        cand = set()
        for order in range(2, self.n + 1):
            cand |= set(self.counts[order][tuple(ctx[-(order - 1):])].keys())
        cand |= set([w for w, _ in self.counts[1][()].most_common(extra)])
        return cand

    def rank_of(self, w, ctx, k=5):
        cand = self.candidates(ctx)
        if w not in cand:
            return 99
        scored = sorted(((self.prob(x, ctx), x) for x in cand if x != w), reverse=True)
        rank = 1 + sum(1 for p, _ in scored if p > self.prob(w, ctx))
        return rank

    def score(self, sentences):
        logp, n_tok, top1, top5, ctx_seen = 0.0, 0, 0, 0, 0
        surprisals = []
        for sent in sentences:
            toks = ["<s>"] * (self.n - 1) + sent + ["</s>"]
            for i in range(self.n - 1, len(toks)):
                ctx, w = toks[:i], toks[i]
                p = self.prob(w, ctx)
                lp = math.log(p)
                logp += lp
                surprisals.append(-lp / math.log(2))
                n_tok += 1
                full_ctx = tuple(ctx[-(self.n - 1):]) if self.n > 1 else ()
                if full_ctx in self.totals[self.n]:
                    ctx_seen += 1
                rank = self.rank_of(w, ctx)
                top1 += rank == 1
                top5 += rank <= 5
        bits = -logp / n_tok / math.log(2)
        surprisals.sort()
        q = lambda r: surprisals[min(len(surprisals) - 1, int(len(surprisals) * r))]
        return {
            "ppl": 2 ** bits,
            "bits": bits,
            "top1": top1 / n_tok,
            "top5": top5 / n_tok,
            "ctx_seen": ctx_seen / n_tok,
            "median": q(0.5),
            "p90": q(0.9),
            "p99": q(0.99),
            "max": surprisals[-1],
        }


t0 = time.time()
base = __file__.rsplit("/", 2)[0]
sents = load_sentences(base + "/data/pride_and_prejudice.txt")
random.seed(SEED)
random.shuffle(sents)
cut = int(len(sents) * 0.9)
train, test = sents[:cut], sents[cut:]
train_tokens = sum(len(s) + 1 for s in train)
test_tokens = sum(len(s) + 1 for s in test)
print(f"[corpus] sentences={len(sents)} train={len(train)} test={len(test)}")
print(f"[tokens] train={train_tokens} test={test_tokens}")

models = {f"{n}-gram": NGramLM(n) for n in [1, 2, 3, 4]}
for m in models.values():
    m.train(train)
print(f"[vocab] V={models['4-gram'].V}  (含 <s>/</s>)")

print("\n== 1. 留出集上的困惑度 / 比特数 / 猜中率 ==")
print(f"{'model':>7s} {'PPL':>9s} {'bits/tok':>9s} {'top-1':>7s} {'top-5':>7s} {'ctx_seen':>9s}")
results = {}
for name, m in models.items():
    r = m.score(test)
    results[name] = r
    print(f"{name:>7s} {r['ppl']:9.1f} {r['bits']:9.2f} {r['top1']:7.1%} "
          f"{r['top5']:7.1%} {r['ctx_seen']:9.1%}")

print("\n== 2. 恒等式核对：PPL 应等于 2^(bits/token) ==")
for name, r in results.items():
    print(f"{name}: 2^{r['bits']:.4f} = {2 ** r['bits']:.2f} (报告值 {r['ppl']:.2f})")

print("\n== 3. 平均比特数掩盖了长尾：4-gram 每个词元的 surprisal ==")
r = results["4-gram"]
print(f"median={r['median']:.2f} bits  p90={r['p90']:.2f}  p99={r['p99']:.2f}  max={r['max']:.2f}")

print("\n== 4. 香农游戏：给定前缀的下一个词 top-5 ==")
for prefix in ["it is a truth universally acknowledged", "i have no", "the marriage of"]:
    ctx = TOKEN_RE.findall(prefix.lower())
    print(f"[{prefix}]")
    for name, m in models.items():
        ranked = sorted(((m.prob(w, ctx), w) for w in m.candidates(ctx)), reverse=True)[:5]
        top = ", ".join(f"{w} {p:.3f}" for p, w in ranked)
        print(f"  {name:>7s}: {top}")

print(f"\n[done] elapsed={time.time() - t0:.2f}s exit=0")
