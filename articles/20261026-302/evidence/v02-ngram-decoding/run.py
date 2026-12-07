"""
同一个模型，两种人格：用 trigram 语言模型实证解码策略如何决定输出性格。

语料: SLP3 第 3 章中英对照译文的英文原文( blockquote 行, 即 labs03 同源语料 )
模型: 词级 trigram + add-k 平滑 —— 结构极简, 解码策略是唯一变量
"""
import re, random
from collections import Counter, defaultdict

random.seed(42)

PATH = "/home/yuanwu/books/slp3/zh/md/03-ngram-language-models.dual.md"

def load_english(path):
    buf = [ln for ln in open(path, encoding="utf-8") if ln.lstrip().startswith(">")]
    text = re.sub(r"[^a-z' ]", " ", " ".join(buf).lower())
    return re.sub(r" +", " ", text).strip().split()

tokens = load_english(PATH)
print(f"语料规模: {len(tokens)} 词 (SLP3 第3章英文原文)")
print(f"词表大小: {len(set(tokens))}")
print()

# ---- trigram 模型 + add-k 平滑 ----
V = len(set(tokens))
bigram_counts = Counter(zip(tokens, tokens[1:]))
trigram_counts = Counter(zip(tokens, tokens[1:], tokens[2:]))
ctx_counts = Counter((a, b) for a, b, _ in zip(tokens, tokens[1:], tokens[2:]))

K = 0.01
def prob(w, ctx):
    return (trigram_counts.get((ctx[0], ctx[1], w), 0) + K) / (ctx_counts.get(ctx, 0) + K * V)

def distribution(ctx):
    # 只在语料中出现过的词上计算(其余词概率被平滑摊薄, 对定性结论无影响)
    cands = set(w for (_, _, w) in trigram_counts if True)
    ps = {w: prob(w, ctx) for w in cands}
    tot = sum(ps.values())
    return {w: p / tot for w, p in ps.items()}

# ---- 解码策略: 输入同一个分布, 输出不同的词 ----
def decode_step(dist, strategy, rng, tau=1.0, k=10, p_thresh=0.9):
    items = sorted(dist.items(), key=lambda x: -x[1])
    if strategy == "greedy":
        return items[0][0], items[0][1]
    if strategy == "sample":      # 纯随机采样 (相当于 τ=1, 无截断)
        tau_eff = 1.0
    else:                          # temp / temp+topk / topp
        tau_eff = tau
    # 截断策略
    if strategy == "temp_topk":
        items = items[:k]
    if strategy == "topp":
        acc, keep = 0.0, []
        for w, p in items:
            keep.append((w, p)); acc += p
            if acc >= p_thresh: break
        items = keep
    ws = [w for w, _ in items]
    ps = [p for _, p in items]
    # 温度缩放
    import math
    logit = [math.log(p) / tau_eff for p in ps]
    m = max(logit); e = [math.exp(x - m) for x in logit]; s = sum(e)
    ps = [x / s for x in e]
    x = rng.random(); acc = 0.0
    for w, p in zip(ws, ps):
        acc += p
        if x <= acc:
            return w, dist[w]   # 返回该词在原始分布里的真实概率
    return ws[-1], dist[ws[-1]]

def generate(seed, strategy, n=40, tau=1.0, k=10, p_thresh=0.9):
    rng = random.Random(hash((tuple(seed), strategy, tau, k)) & 0xffffffff)
    ctx = tuple(seed)
    out = list(seed)
    chosen_min_p = 1.0
    for _ in range(n):
        dist = distribution(ctx)
        w, p_orig = decode_step(dist, strategy, rng, tau, k, p_thresh)
        chosen_min_p = min(chosen_min_p, p_orig)
        out.append(w)
        ctx = (ctx[1], w)
        if w == ".":
            break
    return out, chosen_min_p

# ---- 指标: distinct-2 与 seq-rep-4 (Welleck et al. 2020 的重复度指标) ----
def distinct2(words):
    b = list(zip(words, words[1:]))
    return len(set(b)) / max(len(b), 1)

def seqrep4(words):
    g = list(zip(words, words[1:], words[2:], words[3:]))
    if not g: return 0.0
    return 1.0 - len(set(g)) / len(g)

SEEDS = [("the", "model"), ("language", "models"), ("in", "this")]
STRATS = [("greedy", {}), ("sample", {}), ("temp", {"tau": 0.7}), ("temp_topk", {"tau": 0.7, "k": 10})]

print("=" * 78)
print("同一个 trigram 模型, 四种解码策略, 每种生成 3 段(每段 ≤40 词)")
print("=" * 78)
for name, kw in STRATS:
    reps, d2s, minps, samples = [], [], [], []
    for si, seed in enumerate(SEEDS):
        words, minp = generate(seed, name, **kw)
        samples.append(" ".join(words))
        reps.append(seqrep4(words)); d2s.append(distinct2(words)); minps.append(minp)
    print(f"\n### {name} {kw}")
    for s in samples:
        print(f"  > {s[:150]}")
    print(f"  distinct-2 = {sum(d2s)/len(d2s):.3f}  (越高越多样; 人类文本 ≈ 高)")
    print(f"  seq-rep-4  = {sum(reps)/len(reps):.3f}  (越高越复读; 人类文本 ≈ 0.006, Welleck 2020)")
    print(f"  被选词中最低原始概率 = {min(minps):.2e}")

print()
print("=" * 78)
print("关键对照实验")
print("=" * 78)
# 1) 贪心 = 确定性: 同 seed 两次生成完全一致
a, _ = generate(SEEDS[0], "greedy"); b, _ = generate(SEEDS[0], "greedy")
print(f"[确定性] 贪心解码同一起点生成两次, 结果完全一致: {a == b}")
# 2) 贪心陷入循环
print(f"[复读]   贪心样本: {' '.join(a[:30])}")
# 3) 纯采样选到的长尾词
_, minp = generate(SEEDS[1], "sample")
words_s, _ = generate(SEEDS[1], "sample")
print(f"[胡说]   纯采样样本: {' '.join(words_s[:30])}")
# 统计纯采样全部生成步里被选中的低概率词 (聚合所有上下文)
rng = random.Random(7)
low_chosen, total_steps = [], 0
for seed in SEEDS:
    ctx = tuple(seed)
    for _ in range(40):
        dist = distribution(ctx)
        w, p = decode_step(dist, "sample", rng)
        total_steps += 1
        if p < 1e-3:
            low_chosen.append((p, ctx, w))
        ctx = (ctx[1], w)
print(f"[长尾]   纯采样 {total_steps} 个生成步中, 选中原始概率 <1e-3 的词 {len(low_chosen)} 次")
print(f"          其中最低 5 个 (真实概率, 上下文 -> 选中词):")
for p, ctx, w in sorted(low_chosen)[:5]:
    print(f"            p={p:.2e}   {ctx} -> '{w}'")
