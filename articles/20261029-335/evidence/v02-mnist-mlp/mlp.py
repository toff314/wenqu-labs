"""Hand-written MLP on MNIST with NumPy only. Produces real numbers for the article."""
import gzip, json, os, struct, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MNIST = os.path.join(HERE, "mnist")
OUT = HERE
np.random.seed(42)


def load_images(path):
    with gzip.open(path, "rb") as f:
        magic, n, rows, cols = struct.unpack(">IIII", f.read(16))
        assert magic == 2051, magic
        data = np.frombuffer(f.read(), dtype=np.uint8)
    return data.reshape(n, rows * cols).astype(np.float32) / 255.0


def load_labels(path):
    with gzip.open(path, "rb") as f:
        magic, n = struct.unpack(">II", f.read(8))
        assert magic == 2049, magic
        data = np.frombuffer(f.read(), dtype=np.uint8)
    return data.astype(np.int64)


Xtr = load_images(os.path.join(MNIST, "train-images-idx3-ubyte.gz"))
ytr = load_labels(os.path.join(MNIST, "train-labels-idx1-ubyte.gz"))
Xte = load_images(os.path.join(MNIST, "t10k-images-idx3-ubyte.gz"))
yte = load_labels(os.path.join(MNIST, "t10k-labels-idx1-ubyte.gz"))

N = Xtr.shape[0]
dim_in, dim_hid, dim_out = 784, 128, 10


def one_hot(y, k=10):
    m = np.zeros((y.size, k), dtype=np.float32)
    m[np.arange(y.size), y] = 1.0
    return m


def init_params(seed=42):
    rng = np.random.default_rng(seed)
    W1 = (rng.standard_normal((dim_in, dim_hid)) * np.sqrt(2.0 / dim_in)).astype(np.float32)
    b1 = np.zeros(dim_hid, dtype=np.float32)
    W2 = (rng.standard_normal((dim_hid, dim_out)) * np.sqrt(2.0 / dim_hid)).astype(np.float32)
    b2 = np.zeros(dim_out, dtype=np.float32)
    return {"W1": W1, "b1": b1, "W2": W2, "b2": b2}


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def forward(params, X):
    Z1 = X @ params["W1"] + params["b1"]
    A1 = np.maximum(Z1, 0.0)
    Z2 = A1 @ params["W2"] + params["b2"]
    probs = softmax(Z2)
    return probs, {"X": X, "Z1": Z1, "A1": A1, "probs": probs}


def cross_entropy(probs, y):
    m = y.size
    return float(-np.log(probs[np.arange(m), y] + 1e-12).mean())


def backward(params, cache, y):
    X, Z1, A1, probs = cache["X"], cache["Z1"], cache["A1"], cache["probs"]
    m = X.shape[0]
    Y = one_hot(y, dim_out)
    dZ2 = (probs - Y) / m
    dW2 = A1.T @ dZ2
    db2 = dZ2.sum(axis=0)
    dA1 = dZ2 @ params["W2"].T
    dZ1 = dA1 * (Z1 > 0)
    dW1 = X.T @ dZ1
    db1 = dZ1.sum(axis=0)
    return {"W1": dW1, "b1": db1, "W2": dW2, "b2": db2}


def accuracy(params, X, y):
    probs, _ = forward(params, X)
    return float((probs.argmax(1) == y).mean())


def num_grad_check():
    """Compare analytic and central-difference gradients on a few parameters."""
    n = 4
    Xs, ys = Xtr[:n], ytr[:n]
    p = init_params(7)
    probs, cache = forward(p, Xs)
    grads = backward(p, cache, ys)
    eps = 1e-3
    checks = []
    rng = np.random.default_rng(0)
    for name, shape in [("W1", (dim_in, dim_hid)), ("b1", (dim_hid,)),
                        ("W2", (dim_hid, dim_out)), ("b2", (dim_out,))]:
        for _ in range(3):
            idx = tuple(rng.integers(0, s) for s in shape) if len(shape) else ()
            if len(shape) == 0:
                idx = (int(rng.integers(0, shape[0])),)
            flat = idx[0] if len(idx) == 1 else idx
            orig = p[name][flat]
            p[name][flat] = orig + eps
            lp = cross_entropy(forward(p, Xs)[0], ys)
            p[name][flat] = orig - eps
            lm = cross_entropy(forward(p, Xs)[0], ys)
            p[name][flat] = orig
            numeric = (lp - lm) / (2 * eps)
            analytic = grads[name][flat]
            rel = abs(numeric - analytic) / max(1e-8, abs(numeric) + abs(analytic))
            checks.append({"param": name, "analytic": float(analytic),
                           "numeric": float(numeric), "rel_err": float(rel)})
    return checks


def train(optimizer="adam", epochs=8, batch=64, lr=1e-3):
    rng = np.random.default_rng(123)
    params = init_params(42)
    state = {k: np.zeros_like(v) for k, v in params.items()}
    state2 = {k: np.zeros_like(v) for k, v in params.items()}
    step = 0
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    hist = {"epoch": [], "train_loss": [], "train_acc": [], "test_acc": [], "seconds": []}
    for ep in range(1, epochs + 1):
        t0 = time.time()
        perm = rng.permutation(N)
        total_loss, correct = 0.0, 0
        for s in range(0, N, batch):
            idx = perm[s:s + batch]
            Xb, yb = Xtr[idx], ytr[idx]
            probs, cache = forward(params, Xb)
            loss = cross_entropy(probs, yb)
            total_loss += loss * len(idx)
            correct += int((probs.argmax(1) == yb).sum())
            grads = backward(params, cache, yb)
            step += 1
            if optimizer == "sgd":
                for k in params:
                    params[k] -= lr * grads[k]
            else:
                for k in params:
                    state[k] = beta1 * state[k] + (1 - beta1) * grads[k]
                    state2[k] = beta2 * state2[k] + (1 - beta2) * (grads[k] ** 2)
                    mhat = state[k] / (1 - beta1 ** step)
                    vhat = state2[k] / (1 - beta2 ** step)
                    params[k] -= lr * mhat / (np.sqrt(vhat) + eps)
        dt = time.time() - t0
        hist["epoch"].append(ep)
        hist["train_loss"].append(total_loss / N)
        hist["train_acc"].append(correct / N)
        hist["test_acc"].append(accuracy(params, Xte, yte))
        hist["seconds"].append(dt)
        print(f"{optimizer} ep{ep}: loss={total_loss/N:.4f} train_acc={correct/N:.4f} "
              f"test_acc={hist['test_acc'][-1]:.4f} {dt:.1f}s", flush=True)
    hist["params"] = int(sum(v.size for v in params.values()))
    return params, hist


def logistic_baseline(epochs=5, batch=64, lr=0.1):
    """Single linear layer + softmax: the model that cannot learn XOR-like structure."""
    rng = np.random.default_rng(1)
    W = np.zeros((dim_in, dim_out), dtype=np.float32)
    b = np.zeros(dim_out, dtype=np.float32)
    for ep in range(1, epochs + 1):
        perm = rng.permutation(N)
        for s in range(0, N, batch):
            idx = perm[s:s + batch]
            Xb, yb = Xtr[idx], ytr[idx]
            Z = Xb @ W + b
            P = softmax(Z)
            dZ = (P - one_hot(yb, dim_out)) / len(idx)
            W -= lr * (Xb.T @ dZ)
            b -= lr * dZ.sum(0)
    P = softmax(Xte @ W + b)
    return float((P.argmax(1) == yte).mean())


def xor_demo():
    X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=np.float32)
    y = np.array([0, 1, 1, 0], dtype=np.int64)
    # single layer
    rng = np.random.default_rng(0)
    W = (rng.standard_normal((2, 2)) * 0.5).astype(np.float32)
    b = np.zeros(2, dtype=np.float32)
    for _ in range(2000):
        P = softmax(X @ W + b)
        dZ = (P - one_hot(y, 2)) / 4
        W -= 0.5 * (X.T @ dZ)
        b -= 0.5 * dZ.sum(0)
    single_acc = float((softmax(X @ W + b).argmax(1) == y).mean())

    # hidden layer of 4
    rng = np.random.default_rng(1)
    W1 = (rng.standard_normal((2, 4)) * 1.0).astype(np.float32)
    b1 = np.zeros(4, dtype=np.float32)
    W2 = (rng.standard_normal((4, 2)) * 1.0).astype(np.float32)
    b2 = np.zeros(2, dtype=np.float32)
    for _ in range(5000):
        Z1 = X @ W1 + b1
        A1 = np.maximum(Z1, 0)
        P = softmax(A1 @ W2 + b2)
        dZ2 = (P - one_hot(y, 2)) / 4
        dW2 = A1.T @ dZ2
        db2 = dZ2.sum(0)
        dA1 = dZ2 @ W2.T
        dZ1 = dA1 * (Z1 > 0)
        dW1 = X.T @ dZ1
        db1 = dZ1.sum(0)
        W1 -= 0.5 * dW1; b1 -= 0.5 * db1
        W2 -= 0.5 * dW2; b2 -= 0.5 * db2
    mlp_acc = float((softmax(np.maximum(X @ W1 + b1, 0) @ W2 + b2).argmax(1) == y).mean())
    return {"single_layer_acc": single_acc, "mlp_acc": mlp_acc}


if __name__ == "__main__":
    print("data:", Xtr.shape, ytr.shape, Xte.shape, "params:", sum(init_params()[k].size for k in init_params()))
    print("gradcheck:", flush=True)
    gc = num_grad_check()
    print("max rel err:", max(c["rel_err"] for c in gc), flush=True)
    print("xor:", xor_demo(), flush=True)
    print("logistic baseline...", flush=True)
    t0 = time.time()
    base = logistic_baseline()
    print(f"logistic test acc: {base:.4f} in {time.time()-t0:.1f}s", flush=True)
    print("train adam...", flush=True)
    p_adam, h_adam = train("adam", epochs=8, lr=1e-3)
    print("train sgd...", flush=True)
    p_sgd, h_sgd = train("sgd", epochs=6, lr=0.1)
    result = {
        "config": {"hidden": dim_hid, "params": h_adam["params"], "batch": 64, "epochs_adam": 8,
                   "epochs_sgd": 6, "in": dim_in, "out": dim_out},
        "gradcheck": gc,
        "gradcheck_max_rel_err": max(c["rel_err"] for c in gc),
        "xor": xor_demo(),
        "logistic_test_acc": base,
        "adam": h_adam,
        "sgd": h_sgd,
    }
    with open(os.path.join(OUT, "results.json"), "w") as f:
        json.dump(result, f, indent=2)
    print("saved results.json")
