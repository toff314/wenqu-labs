import time
from collections import Counter
from gensim.models import Word2Vec
from gensim.utils import simple_preprocess

CORPUS = "../corpus/text8"
MAX_TOKENS = 6_000_000
CHUNK = 1000

class Text8Stream:
    def __iter__(self):
        buf, n = [], 0
        with open(CORPUS, encoding="utf-8") as f:
            for tok in simple_preprocess(f.read(MAX_TOKENS * 7)):
                buf.append(tok)
                n += 1
                if len(buf) >= CHUNK:
                    yield buf
                    buf = []
                if n >= MAX_TOKENS:
                    break
        if buf:
            yield buf

print("== v02: CBOW vs Skip-gram, same corpus / dims / window / epochs ==", flush=True)
print("corpus: text8 first 6M tokens, vector_size=100, window=5, negative=5, epochs=3, seed=42", flush=True)

# word frequencies for the rare-word split
freq = Counter()
n = 0
with open(CORPUS, encoding="utf-8") as f:
    for tok in simple_preprocess(f.read(MAX_TOKENS * 7)):
        freq[tok] += 1
        n += 1
        if n >= MAX_TOKENS:
            break
print(f"counted {n:,} tokens, vocab={len(freq):,}", flush=True)

ANALOGIES = [
    ("man", "woman", "king", "queen"),
    ("man", "woman", "prince", "princess"),
    ("man", "woman", "he", "she"),
    ("man", "woman", "him", "her"),
    ("france", "paris", "italy", "rome"),
    ("france", "paris", "germany", "berlin"),
    ("france", "paris", "japan", "tokyo"),
    ("france", "paris", "england", "london"),
    ("big", "bigger", "small", "smaller"),
    ("big", "biggest", "small", "smallest"),
    ("good", "better", "bad", "worse"),
    ("good", "best", "bad", "worst"),
    ("walk", "walked", "swim", "swam"),
    ("walk", "walking", "swim", "swimming"),
    ("mouse", "mice", "dollar", "dollars"),
    ("work", "works", "speak", "speaks"),
    ("eat", "ate", "drink", "drank"),
    ("go", "went", "run", "ran"),
    ("china", "chinese", "japan", "japanese"),
    ("america", "american", "france", "french"),
    ("dog", "dogs", "cat", "cats"),
    ("child", "children", "man", "men"),
    ("fast", "faster", "slow", "slower"),
    ("rome", "italy", "paris", "france"),
]
SEMANTIC_N = 8  # first 8 are semantic, rest syntactic

answers = [d for _, _, _, d in ANALOGIES]
freqs = sorted(freq.get(w, 0) for w in answers)
median_f = freqs[len(freqs) // 2]
print(f"median answer frequency = {median_f}", flush=True)

def evaluate(wv, tag):
    ok_sem = ok_syn = ok_rare = n_sem = n_syn = n_rare = 0
    for i, (a, b, c, d) in enumerate(ANALOGIES):
        if not all(w in wv for w in (a, b, c, d)):
            continue
        pred = wv.most_similar(positive=[b, c], negative=[a], topn=1)[0][0]
        hit = pred == d
        if i < SEMANTIC_N:
            n_sem += 1; ok_sem += hit
        else:
            n_syn += 1; ok_syn += hit
        if freq.get(d, 0) <= median_f:
            n_rare += 1; ok_rare += hit
        print(f"  [{tag}] {a}:{b} :: {c}:? -> {pred} (expect {d}) {'OK' if hit else 'X'}", flush=True)
    total = ok_sem + ok_syn
    print(f"[{tag}] semantic {ok_sem}/{n_sem}, syntactic {ok_syn}/{n_syn}, total {total}/{n_sem+n_syn}, rare-answer {ok_rare}/{n_rare}", flush=True)
    return ok_sem, ok_syn, ok_rare

results = {}
for sg, name in [(0, "CBOW"), (1, "Skip-gram")]:
    t0 = time.time()
    m = Word2Vec(sentences=Text8Stream(), vector_size=100, window=5, min_count=5,
                 sg=sg, negative=5, hs=0, workers=3, epochs=3, seed=42)
    dt = time.time() - t0
    print(f"\n[{name}] trained in {dt:.1f}s, vocab={len(m.wv):,}", flush=True)
    results[name] = (dt,) + evaluate(m.wv, name)
    del m

print("\n== summary ==", flush=True)
for name, (dt, s, y, r) in results.items():
    print(f"{name:10s} time={dt:6.1f}s  semantic={s}/8  syntactic={y}/16  rare={r}", flush=True)
print("DONE")
