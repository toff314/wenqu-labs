import time
import numpy as np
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

print("== v01: reproduce king - man + woman = queen (text8, streaming) ==", flush=True)
corpus = Text8Stream()
t0 = time.time()
model = Word2Vec(
    sentences=corpus,
    vector_size=100,
    window=10,
    min_count=5,
    sg=1,
    negative=5,
    hs=0,
    workers=3,
    epochs=3,
    seed=42,
)
print(f"trained skip-gram 100d in {time.time()-t0:.1f}s, vocab={len(model.wv):,}", flush=True)

wv = model.wv
print("\n-- analogy 1: king - man + woman = ? --")
for w, s in wv.most_similar(positive=["king", "woman"], negative=["man"], topn=5):
    print(f"  {w:15s} {s:.4f}")

print("\n-- analogy 2: paris - france + italy = ? --")
for w, s in wv.most_similar(positive=["paris", "italy"], negative=["france"], topn=5):
    print(f"  {w:15s} {s:.4f}")

print("\n-- analogy 3: walking - walked + swimming = ? --")
for w, s in wv.most_similar(positive=["walking", "swimming"], negative=["walked"], topn=5):
    print(f"  {w:15s} {s:.4f}")

print("\n-- dense vector distances (cosine similarity) --")
for a, b in [("cat", "dog"), ("cat", "paris"), ("king", "queen"), ("king", "man"), ("paris", "london"), ("paris", "banana")]:
    print(f"  cos({a},{b}) = {wv.similarity(a, b):.4f}")

print("\n-- one-hot comparison: every pair is orthogonal --")
vocab_demo = ["cat", "dog", "paris"]
V = 50000
onehot = {w: np.zeros(V) for w in vocab_demo}
for i, w in enumerate(vocab_demo):
    onehot[w][i] = 1.0
for a in vocab_demo:
    for b in vocab_demo:
        if a < b:
            va, vb = onehot[a], onehot[b]
            cos = float(va @ vb / (np.linalg.norm(va) * np.linalg.norm(vb)))
            print(f"  one-hot cos({a},{b}) = {cos:.4f}")

print("\n-- gender direction: offset(king->queen) vs offset(he->she) --")
off1 = wv["queen"] - wv["king"]
off2 = wv["she"] - wv["he"]
cos_off = float(off1 @ off2 / (np.linalg.norm(off1) * np.linalg.norm(off2)))
print(f"  cos(queen-king, she-he) = {cos_off:.4f}")

print("\n-- nearest neighbors of 'king' --")
for w, s in wv.most_similar("king", topn=8):
    print(f"  {w:15s} {s:.4f}")
print("DONE")
