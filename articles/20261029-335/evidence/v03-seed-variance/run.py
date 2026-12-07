import os, sys, json, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "v02-mnist-mlp"))
import mlp

Xtr, ytr, Xte, yte = mlp.Xtr, mlp.ytr, mlp.Xte, mlp.yte
N = mlp.N
dim_in, dim_hid, dim_out = mlp.dim_in, mlp.dim_hid, mlp.dim_out


def train_seed(seed=42, epochs=5, lr=1e-3, batch=64):
    rng = np.random.default_rng(seed)
    P = mlp.init_params(seed)
    m = {k: np.zeros_like(v) for k, v in P.items()}
    v = {k: np.zeros_like(x) for k, x in P.items()}
    b1, b2, eps, step = 0.9, 0.999, 1e-8, 0
    hist = []
    for ep in range(1, epochs + 1):
        perm = rng.permutation(N)
        for s in range(0, N, batch):
            idx = perm[s:s + batch]
            Xb, yb = Xtr[idx], ytr[idx]
            probs, cache = mlp.forward(P, Xb)
            grads = mlp.backward(P, cache, yb)
            step += 1
            for k in P:
                m[k] = b1 * m[k] + (1 - b1) * grads[k]
                v[k] = b2 * v[k] + (1 - b2) * (grads[k] ** 2)
                P[k] -= lr * (m[k] / (1 - b1 ** step)) / (np.sqrt(v[k] / (1 - b2 ** step)) + eps)
        hist.append(mlp.accuracy(P, Xte, yte))
    return hist, P


t0 = time.time()
seed_hist = []
for seed in [0, 1, 2, 3, 4]:
    h, _ = train_seed(seed=seed, epochs=5)
    seed_hist.append({"seed": seed, "test_acc": h})
    print(f"seed {seed}: " + " ".join(f"{a:.4f}" for a in h), flush=True)

# full 8-epoch model for per-class analysis
h8, P8 = train_seed(seed=42, epochs=8)
print("seed42 8ep:", " ".join(f"{a:.4f}" for a in h8), flush=True)

probs, _ = mlp.forward(P8, Xte)
pred = probs.argmax(1)
conf = np.zeros((10, 10), dtype=int)
for t, p in zip(yte, pred):
    conf[t, p] += 1
per_class = (conf.diagonal() / conf.sum(1))
print("per_class:", {i: round(float(a), 4) for i, a in enumerate(per_class)}, flush=True)
pairs = []
for i in range(10):
    for j in range(10):
        if i != j:
            pairs.append((int(conf[i, j]), i, j))
pairs.sort(reverse=True)
print("top_confusions:", pairs[:8], flush=True)

accs = [s["test_acc"][-1] for s in seed_hist]
print("seed5_acc mean/std/min/max:", float(np.mean(accs)), float(np.std(accs)),
      float(np.min(accs)), float(np.max(accs)), flush=True)
print("elapsed", round(time.time() - t0, 1), flush=True)
json.dump({"seed_hist": seed_hist, "per_class": per_class.tolist(),
           "top_confusions": pairs[:8], "h8": h8},
          open(os.path.join(HERE, "seed_variance.json"), "w"), indent=2)
