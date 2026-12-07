"""A minimal class-conditional DDPM on MNIST (32x32), PyTorch CPU.

Everything the article claims as "measured" is produced by this script.
Run: python3 train_diffusion.py
"""
import math
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, Subset
import torchvision
from torchvision import transforms

torch.manual_seed(42)
np.random.seed(42)
torch.set_num_threads(4)

DEVICE = "cpu"
T = 1000
BASE = 32
OUT = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(os.path.dirname(OUT), "figs")
os.makedirs(FIG, exist_ok=True)

betas = torch.linspace(1e-4, 0.02, T, device=DEVICE)
alphas = 1.0 - betas
alpha_bar = torch.cumprod(alphas, dim=0)
alpha_bar_prev = torch.cat([torch.ones(1, device=DEVICE), alpha_bar[:-1]])


def build_data():
    tf = transforms.Compose([
        transforms.Pad(2),
        transforms.ToTensor(),
        transforms.Normalize([0.5], [0.5]),
    ])
    train_ds = torchvision.datasets.MNIST(root=os.path.join(OUT, "data"), train=True,
                                          download=False, transform=tf)
    test_ds = torchvision.datasets.MNIST(root=os.path.join(OUT, "data"), train=False,
                                         download=False, transform=tf)
    train_ds = Subset(train_ds, torch.randperm(len(train_ds))[:12000])
    test_ds = Subset(test_ds, range(2000))
    return train_ds, test_ds


def timestep_embedding(t, dim=64):
    half = dim // 2
    freqs = torch.exp(-math.log(10000) * torch.arange(half, device=t.device) / (half - 1))
    args = t[:, None].float() * freqs[None]
    return torch.cat([torch.sin(args), torch.cos(args)], dim=-1)


class ResBlock(nn.Module):
    def __init__(self, cin, cout, emb_dim=128):
        super().__init__()
        self.norm1 = nn.GroupNorm(8, cin)
        self.conv1 = nn.Conv2d(cin, cout, 3, padding=1)
        self.emb = nn.Linear(emb_dim, cout)
        self.norm2 = nn.GroupNorm(8, cout)
        self.conv2 = nn.Conv2d(cout, cout, 3, padding=1)
        self.skip = nn.Conv2d(cin, cout, 1) if cin != cout else nn.Identity()

    def forward(self, x, emb):
        h = self.conv1(F.silu(self.norm1(x)))
        h = h + self.emb(F.silu(emb))[:, :, None, None]
        h = self.conv2(F.silu(self.norm2(h)))
        return h + self.skip(x)


class TinyUNet(nn.Module):
    def __init__(self, base=32, num_classes=10, emb_dim=128):
        super().__init__()
        self.time_mlp = nn.Sequential(nn.Linear(64, emb_dim), nn.SiLU(), nn.Linear(emb_dim, emb_dim))
        self.label_emb = nn.Embedding(num_classes + 1, emb_dim)
        self.in_conv = nn.Conv2d(1, base, 3, padding=1)
        self.d1 = ResBlock(base, base, emb_dim)
        self.d2 = ResBlock(base, base * 2, emb_dim)
        self.mid = ResBlock(base * 2, base * 2, emb_dim)
        self.u1 = ResBlock(base * 4, base, emb_dim)
        self.u2 = ResBlock(base * 2, base, emb_dim)
        self.out = nn.Conv2d(base, 1, 3, padding=1)

    def forward(self, x, t, y):
        emb = self.time_mlp(timestep_embedding(t)) + self.label_emb(y)
        h0 = self.in_conv(x)
        h1 = self.d1(h0, emb)
        h2 = self.d2(F.avg_pool2d(h1, 2), emb)
        m = self.mid(F.avg_pool2d(h2, 2), emb)
        u1 = F.interpolate(m, scale_factor=2, mode="nearest")
        u1 = self.u1(torch.cat([u1, h2], dim=1), emb)
        u2 = F.interpolate(u1, scale_factor=2, mode="nearest")
        u2 = self.u2(torch.cat([u2, h1], dim=1), emb)
        return self.out(u2)


def q_sample(x0, t, noise):
    ab = alpha_bar[t][:, None, None, None]
    return ab.sqrt() * x0 + (1 - ab).sqrt() * noise


@torch.no_grad()
def ddpm_sample(model, n, labels=None, seed=0):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 1, 32, 32, generator=g)
    y = torch.full((n,), 10, dtype=torch.long) if labels is None else labels
    for i in reversed(range(T)):
        t = torch.full((n,), i, dtype=torch.long)
        eps = model(x, t, y)
        a, ab, abp = alphas[i], alpha_bar[i], alpha_bar_prev[i]
        mean = (x - (1 - a) / (1 - ab).sqrt() * eps) / a.sqrt()
        if i > 0:
            var = betas[i] * (1 - abp) / (1 - ab)
            x = mean + var.sqrt() * torch.randn(x.shape, generator=g)
        else:
            x = mean
    return x


@torch.no_grad()
def ddim_sample(model, n, labels=None, steps=50, seed=0, guidance=1.0):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 1, 32, 32, generator=g)
    y = torch.full((n,), 10, dtype=torch.long) if labels is None else labels
    ts = torch.linspace(T - 1, 0, steps).long().tolist()
    for i, t_cur in enumerate(ts):
        t = torch.full((n,), t_cur, dtype=torch.long)
        if guidance != 1.0:
            eps_u = model(x, t, torch.full_like(y, 10))
            eps_c = model(x, t, y)
            eps = eps_u + guidance * (eps_c - eps_u)
        else:
            eps = model(x, t, y)
        ab = alpha_bar[t_cur]
        x0 = ((x - (1 - ab).sqrt() * eps) / ab.sqrt()).clamp(-1, 1)
        t_next = ts[i + 1] if i + 1 < len(ts) else -1
        ab_next = alpha_bar[t_next] if t_next >= 0 else torch.tensor(1.0, device=DEVICE)
        x = ab_next.sqrt() * x0 + (1 - ab_next).sqrt() * eps
    return x


def save_grid(imgs, path, nrow=8, title=None):
    imgs = (imgs.clamp(-1, 1) + 1) / 2
    grid = torchvision.utils.make_grid(imgs, nrow=nrow, padding=2)
    fig, ax = plt.subplots(figsize=(nrow * 0.9, max(1.4, nrow * 0.55)))
    ax.imshow(grid.permute(1, 2, 0).numpy(), cmap="gray")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def train(epochs=16):
    train_ds, _ = build_data()
    model = TinyUNet(BASE).to(DEVICE)
    n_params = sum(p.numel() for p in model.parameters())
    print(f"params: {n_params/1e6:.3f}M", flush=True)

    loader = DataLoader(train_ds, batch_size=64, shuffle=True, num_workers=0)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-4, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs * len(loader))

    loss_log = []
    t0 = time.time()
    for epoch in range(epochs):
        model.train()
        running = 0.0
        for x, y in loader:
            t = torch.randint(0, T, (x.size(0),))
            noise = torch.randn_like(x)
            xt = q_sample(x, t, noise)
            y_in = torch.where(torch.rand_like(y.float()) < 0.15,
                               torch.full_like(y, 10), y)
            pred = model(xt, t, y_in)
            loss = F.mse_loss(pred, noise)
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            running += loss.item() * x.size(0)
        avg = running / len(train_ds)
        loss_log.append(avg)
        print(f"epoch {epoch+1:02d}/{epochs}  loss={avg:.4f}  "
              f"elapsed={time.time()-t0:.1f}s", flush=True)
        torch.save(model.state_dict(), os.path.join(OUT, "tiny_unet_mnist.pt"))
        np.save(os.path.join(OUT, "loss_log.npy"), np.array(loss_log))

    torch.save(model.state_dict(), os.path.join(OUT, "tiny_unet_mnist.pt"))
    np.save(os.path.join(OUT, "loss_log.npy"), np.array(loss_log))

    plt.figure(figsize=(6, 3.2))
    plt.plot(range(1, epochs + 1), loss_log, marker="o", ms=3)
    plt.xlabel("epoch"); plt.ylabel("MSE(eps, eps_hat)"); plt.title("Training loss")
    plt.grid(alpha=.3); plt.tight_layout()
    plt.savefig(os.path.join(FIG, "fig_loss.png"), dpi=160)
    plt.close()
    return model


def make_samples(model):
    s = ddpm_sample(model, 16, labels=None, seed=1)
    save_grid(s, os.path.join(FIG, "fig_samples_uncond.png"), nrow=8,
              title="DDPM 1000 steps, unconditional (null label)")

    labels = torch.arange(10).repeat_interleave(2)
    s = ddim_sample(model, 20, labels=labels, steps=50, guidance=3.0, seed=2)
    save_grid(s, os.path.join(FIG, "fig_samples_ddim.png"), nrow=10,
              title="DDIM 50 steps, CFG w=3.0, labels 0-9 x2")

    for w in [0.0, 1.0, 3.0, 7.0]:
        lab = torch.full((10,), 3, dtype=torch.long)
        s = ddim_sample(model, 10, labels=lab, steps=50, guidance=w, seed=3)
        save_grid(s, os.path.join(FIG, f"fig_cfg_w{int(w)}.png"), nrow=10,
                  title=f"CFG w={w}")


if __name__ == "__main__":
    model = train(int(os.environ.get("EPOCHS", "16")))
    make_samples(model)
    print("all done")
