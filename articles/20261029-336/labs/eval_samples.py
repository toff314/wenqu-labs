"""Evaluate DDPM vs DDIM sample quality with a small MNIST classifier.

The classifier is a proxy for "does this look like a digit?" -- not a FID.
"""
import importlib.util, os, time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Subset
import torchvision
from torchvision import transforms

spec = importlib.util.spec_from_file_location("m", os.path.join(os.path.dirname(__file__), "train_diffusion.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
torch.manual_seed(1)


class Clf(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(1, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
            nn.Flatten(), nn.Linear(64 * 8 * 8, 128), nn.ReLU(), nn.Linear(128, 10))

    def forward(self, x):
        return self.net(x)


def train_clf():
    path = os.path.join(m.OUT, "mnist_clf.pt")
    clf = Clf()
    if os.path.exists(path):
        clf.load_state_dict(torch.load(path)); return clf.eval()
    tf = transforms.Compose([transforms.Pad(2), transforms.ToTensor(), transforms.Normalize([0.5], [0.5])])
    ds = torchvision.datasets.MNIST(root=os.path.join(m.OUT, "data"), train=True, download=False, transform=tf)
    ds = Subset(ds, torch.randperm(len(ds))[:20000])
    dl = DataLoader(ds, batch_size=128, shuffle=True)
    opt = torch.optim.Adam(clf.parameters(), 1e-3)
    for ep in range(3):
        for x, y in dl:
            loss = F.cross_entropy(clf(x), y)
            opt.zero_grad(); loss.backward(); opt.step()
        print("clf epoch", ep, "loss", loss.item(), flush=True)
    torch.save(clf.state_dict(), path)
    return clf.eval()


@torch.no_grad()
def ddim_noclamp(model, n, steps, seed=1):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 1, 32, 32, generator=g)
    y = torch.full((n,), 10, dtype=torch.long)
    ts = torch.linspace(m.T - 1, 0, steps).long().tolist()
    for i, tc in enumerate(ts):
        t = torch.full((n,), tc, dtype=torch.long)
        eps = model(x, t, y)
        ab = m.alpha_bar[tc]
        x0 = (x - (1 - ab).sqrt() * eps) / ab.sqrt()
        tn = ts[i + 1] if i + 1 < len(ts) else -1
        abn = m.alpha_bar[tn] if tn >= 0 else torch.tensor(1.0)
        x = abn.sqrt() * x0 + (1 - abn).sqrt() * eps
    return x


def main():
    clf = train_clf()
    model = m.TinyUNet(); model.load_state_dict(torch.load(os.path.join(m.OUT, "tiny_unet_mnist.pt"))); model.eval()
    rows = []
    all_imgs = {}
    for name, steps, fn in [("DDPM", 1000, None), ("DDIM", 500, ddim_noclamp),
                            ("DDIM", 200, ddim_noclamp), ("DDIM", 100, ddim_noclamp),
                            ("DDIM", 50, ddim_noclamp)]:
        t0 = time.time()
        imgs = m.ddpm_sample(model, 32, labels=None, seed=7) if fn is None else fn(model, 32, steps, seed=7)
        dt = time.time() - t0
        with torch.no_grad():
            prob = F.softmax(clf(imgs), dim=1)
            conf = prob.max(dim=1).values.mean().item()
            ent = (-(prob * (prob + 1e-8).log()).sum(1)).mean().item()
        rows.append((name, steps, dt, dt / 32, conf, ent))
        all_imgs[f"{name}_{steps}"] = imgs
        print(f"{name} {steps}: {dt:.2f}s total, {dt/32*1000:.1f}ms/img, conf={conf:.3f}, ent={ent:.3f}", flush=True)

    print("\n| sampler | steps | total s | ms/img | classifier conf | entropy |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r[0]} | {r[1]} | {r[2]:.2f} | {r[3]*1000:.1f} | {r[4]:.3f} | {r[5]:.3f} |")

    # combined grid: one row per sampler
    keys = list(all_imgs)
    grid = torch.cat([all_imgs[k] for k in keys], dim=0)
    m.save_grid(grid, os.path.join(m.FIG, "fig_sampler_compare.png"), nrow=8,
                title="Rows: DDPM-1000, DDIM-500, DDIM-200, DDIM-100, DDIM-50")


if __name__ == "__main__":
    main()
