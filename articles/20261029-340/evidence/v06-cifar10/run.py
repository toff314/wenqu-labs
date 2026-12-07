import numpy as np, torch, torch.nn as nn, time
import torchvision.transforms as T
from torchvision.datasets import CIFAR10

torch.set_num_threads(4)
torch.manual_seed(0); np.random.seed(0)

ROOT = "/home/yuanwu/zhihu-wiki/web-system/data/local/articles/20261029/340/evidence"
mean = (0.4914, 0.4822, 0.4465); std = (0.2470, 0.2435, 0.2616)
base_tf = T.Compose([T.ToTensor(), T.Normalize(mean, std)])
aug_tf  = T.Compose([T.RandomCrop(32, padding=4), T.RandomHorizontalFlip(),
                     T.ToTensor(), T.Normalize(mean, std)])

tr_base = CIFAR10(root=ROOT + "/data", train=True, download=False, transform=base_tf)
tr_aug  = CIFAR10(root=ROOT + "/data", train=True, download=False, transform=aug_tf)
te_set  = CIFAR10(root=ROOT + "/data", train=False, download=False, transform=base_tf)

class MLP(nn.Module):
    def __init__(self):
        super().__init__()
        self.f = nn.Sequential(nn.Flatten(), nn.Linear(3072, 1024), nn.ReLU(),
                               nn.Linear(1024, 512), nn.ReLU(), nn.Linear(512, 10))
    def forward(self, x): return self.f(x)

class CNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.f = nn.Sequential(
            nn.Conv2d(3, 32, 3, padding=1), nn.ReLU(),
            nn.Conv2d(32, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(),
            nn.Conv2d(64, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(64, 128, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Flatten(), nn.Linear(128 * 4 * 4, 10))
    def forward(self, x): return self.f(x)

def nparams(m): return sum(p.numel() for p in m.parameters())

def run(name, model, train_set, epochs=10, batch=128):
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    lossf = nn.CrossEntropyLoss()
    trl = torch.utils.data.DataLoader(train_set, batch_size=batch, shuffle=True)
    tel = torch.utils.data.DataLoader(te_set, batch_size=512)
    lines = []
    for ep in range(epochs):
        t = time.time(); model.train(); tot = 0.0
        for xb, yb in trl:
            loss = lossf(model(xb), yb)
            opt.zero_grad(); loss.backward(); opt.step()
            tot += loss.item() * len(xb)
        model.eval(); correct = 0
        with torch.no_grad():
            for xb, yb in tel:
                correct += (model(xb).argmax(1) == yb).sum().item()
        acc = correct / len(te_set)
        line = f"[{name}] epoch {ep+1:2d}/{epochs} train_loss={tot/len(train_set):.4f} test_acc={acc*100:.2f}% ({time.time()-t:.0f}s)"
        print(line, flush=True); lines.append(line)
    return lines, acc

print("[setup] CIFAR-10 train=50000 test=10000, Adam lr=1e-3 batch=128, CPU 4 threads", flush=True)
print(f"[params] MLP={nparams(MLP())}  CNN={nparams(CNN())}", flush=True)

results = {}
lines, acc = run("mlp     ", MLP(), tr_base, epochs=10); results["mlp"] = acc
torch.manual_seed(0)
lines2, acc = run("cnn_noaug", CNN(), tr_base, epochs=10); results["cnn_noaug"] = acc
cnn_noaug = CNN()

torch.manual_seed(0)
cnn = CNN()
lines3, acc = run("cnn_aug ", cnn, tr_aug, epochs=10); results["cnn_aug"] = acc

print("[summary] " + "  ".join(f"{k}={v*100:.2f}%" for k, v in results.items()), flush=True)

# first-layer filters vs Sobel
w = cnn.f[0].weight.detach().numpy()          # (32, 3, 3, 3)
gx = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], float)
gy = np.array([[-1, -2, -1], [0, 0, 0], [1, 2, 1]], float)
gn = np.hypot(gx, gy); gn = gn / gn.std()
best = []
for i in range(32):
    k = w[i].mean(axis=0)                      # 3x3, 通道平均
    k = k / (k.std() + 1e-12)
    cx = np.corrcoef(k.ravel(), gx.ravel())[0, 1]
    cy = np.corrcoef(k.ravel(), gy.ravel())[0, 1]
    cm = np.corrcoef(k.ravel(), gn.ravel())[0, 1]
    best.append(max(abs(cx), abs(cy), abs(cm)))
best = np.array(best)
print(f"[filters] first-layer 32 filters, |corr| with Sobel-x/y/mag: max={best.max():.2f} "
      f"mean={best.mean():.2f} count(|corr|>0.5)={(best>0.5).sum()}/32", flush=True)
np.save(ROOT + "/v06-cifar10/first_layer.npy", w)
print("[done]", flush=True)
