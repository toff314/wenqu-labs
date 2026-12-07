"""Standalone float64 gradient check for a 20->8->3 MLP. No dataset needed."""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(0)
din, dhid, dout = 20, 8, 3
X = rng.standard_normal((5, din))
y = rng.integers(0, dout, 5)
W1 = rng.standard_normal((din, dhid)) * 0.3
b1 = np.zeros(dhid)
W2 = rng.standard_normal((dhid, dout)) * 0.3
b2 = np.zeros(dout)


def fwd(p, X):
    Z1 = X @ p["W1"] + p["b1"]
    A1 = np.maximum(Z1, 0)
    Z2 = A1 @ p["W2"] + p["b2"]
    z = Z2 - Z2.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True), {"X": X, "Z1": Z1, "A1": A1}


def loss(p, X, y):
    P, _ = fwd(p, X)
    return float(-np.log(P[np.arange(len(y)), y] + 1e-12).mean())


def bwd(p, c, y):
    X, Z1, A1 = c["X"], c["Z1"], c["A1"]
    P, _ = fwd(p, X)
    m = len(y)
    Y = np.zeros((m, dout))
    Y[np.arange(m), y] = 1
    dZ2 = (P - Y) / m
    dW2 = A1.T @ dZ2
    db2 = dZ2.sum(0)
    dA1 = dZ2 @ p["W2"].T
    dZ1 = dA1 * (Z1 > 0)
    return {"W1": X.T @ dZ1, "b1": dZ1.sum(0), "W2": dW2, "b2": db2}


p = {"W1": W1, "b1": b1, "W2": W2, "b2": b2}
P, c = fwd(p, X)
g = bwd(p, c, y)
eps = 1e-5
errs = []
r2 = np.random.default_rng(1)
for name in p:
    for _ in range(4):
        idx = tuple(r2.integers(0, s) for s in p[name].shape)
        o = p[name][idx]
        p[name][idx] = o + eps
        lp = loss(p, X, y)
        p[name][idx] = o - eps
        lm = loss(p, X, y)
        p[name][idx] = o
        num = (lp - lm) / (2 * eps)
        ana = g[name][idx]
        errs.append(abs(num - ana) / (abs(num) + abs(ana) + 1e-12))
print("float64 max rel err", max(errs))
json.dump({"max_rel_err": max(errs), "n": len(errs)}, open(os.path.join(HERE, "gc64.json"), "w"))
