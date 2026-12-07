"""2D conditional diffusion toy: 8 Gaussian modes on a ring.

Fast enough to train in ~1 minute on CPU; used in the article to make the
forward/reverse process and classifier-free guidance visible.
"""
import math, os, time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

torch.manual_seed(0); np.random.seed(0)
torch.set_num_threads(4)
OUT = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(os.path.dirname(OUT), "figs")
os.makedirs(FIG, exist_ok=True)
T = 200
K = 8

betas = torch.linspace(1e-4, 0.02, T)
alphas = 1 - betas
ab = torch.cumprod(alphas, 0)
ab_prev = torch.cat([torch.ones(1), ab[:-1]])


def sample_data(n):
    y = torch.randint(0, K, (n,))
    ang = 2 * math.pi * y.float() / K
    center = torch.stack([3 * torch.cos(ang), 3 * torch.sin(ang)], 1)
    return center + 0.25 * torch.randn(n, 2), y


class MLP(nn.Module):
    def __init__(self, h=128):
        super().__init__()
        self.temb = nn.Sequential(nn.Linear(32, h), nn.SiLU(), nn.Linear(h, h))
        self.lemb = nn.Embedding(K + 1, h)  # K = null
        self.net = nn.Sequential(nn.Linear(2 + h, h), nn.SiLU(),
                                 nn.Linear(h, h), nn.SiLU(), nn.Linear(h, 2))

    def forward(self, x, t, y):
        half = 16
        freqs = torch.exp(-math.log(10000) * torch.arange(half) / (half - 1))
        args = t[:, None].float() * freqs[None]
        te = torch.cat([torch.sin(args), torch.cos(args)], -1)
        emb = self.temb(te) + self.lemb(y)
        return self.net(torch.cat([x, emb], -1))


def q_sample(x0, t, noise):
    a = ab[t][:, None]
    return a.sqrt() * x0 + (1 - a).sqrt() * noise


model = MLP()
opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=1e-4)
t0 = time.time()
for step in range(2000):
    x0, y = sample_data(256)
    t = torch.randint(0, T, (256,))
    noise = torch.randn_like(x0)
    y_in = torch.where(torch.rand_like(y.float()) < 0.15, torch.full_like(y, K), y)
    loss = F.mse_loss(model(q_sample(x0, t, noise), t, y_in), noise)
    opt.zero_grad(); loss.backward(); opt.step()
    if step % 500 == 0:
        print(f"step {step} loss {loss.item():.4f}", flush=True)
print("train sec", round(time.time() - t0, 1))

torch.save(model.state_dict(), os.path.join(OUT, "toy2d.pt"))


@torch.no_grad()
def ddpm(n, labels, seed=0, steps=T, guidance=1.0, traj=False):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 2, generator=g)
    traj_list = [x.clone()]
    for i in reversed(range(steps)):
        t = torch.full((n,), i, dtype=torch.long)
        if guidance != 1.0:
            eu = model(x, t, torch.full_like(labels, K))
            ec = model(x, t, labels)
            eps = eu + guidance * (ec - eu)
        else:
            eps = model(x, t, labels)
        a, abt, abp = alphas[i], ab[i], ab_prev[i]
        mean = (x - (1 - a) / (1 - abt).sqrt() * eps) / a.sqrt()
        if i > 0:
            x = mean + (betas[i] * (1 - abp) / (1 - abt)).sqrt() * torch.randn(x.shape, generator=g)
        else:
            x = mean
        if traj:
            traj_list.append(x.clone())
    return (x, torch.stack(traj_list)) if traj else x


@torch.no_grad()
def ddim(n, labels, steps=20, guidance=1.0, seed=0):
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 2, generator=g)
    ts = torch.linspace(T - 1, 0, steps).long().tolist()
    for i, tc in enumerate(ts):
        t = torch.full((n,), tc, dtype=torch.long)
        if guidance != 1.0:
            eu = model(x, t, torch.full_like(labels, K))
            ec = model(x, t, labels)
            eps = eu + guidance * (ec - eu)
        else:
            eps = model(x, t, labels)
        x0 = (x - (1 - ab[tc]).sqrt() * eps) / ab[tc].sqrt()
        tn = ts[i + 1] if i + 1 < len(ts) else -1
        abn = ab[tn] if tn >= 0 else torch.tensor(1.0)
        x = abn.sqrt() * x0 + (1 - abn).sqrt() * eps
    return x


# ---- forward process figure
x0, y0 = sample_data(600)
ang = 2 * math.pi * 3 / K
center = torch.tensor([[3 * math.cos(ang), 3 * math.sin(ang)]])
x_one = center + 0.25 * torch.randn(600, 2)
fig, axes = plt.subplots(1, 5, figsize=(15, 3.2))
for ax, tt in zip(axes, [0, 50, 100, 150, 199]):
    xt = q_sample(x_one, torch.full((600,), tt), torch.randn(600, 2))
    ax.scatter(xt[:, 0], xt[:, 1], s=4, alpha=.5)
    ax.set_xlim(-4.5, 4.5); ax.set_ylim(-4.5, 4.5); ax.set_aspect("equal")
    ax.set_title(f"t={tt}")
    ax.grid(alpha=.2)
fig.suptitle("Forward process q(x_t | x_0): a point cloud dissolves into noise")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2d_forward.png"), dpi=160)
plt.close(fig)

# ---- reverse trajectory figure
lab = torch.full((300,), 3, dtype=torch.long)
_, traj = ddpm(120, lab[:120], seed=1, traj=True)
fig, axes = plt.subplots(1, 5, figsize=(15, 3.2))
for ax, idx in zip(axes, [0, len(traj)//4, len(traj)//2, 3*len(traj)//4, -1]):
    p = traj[idx]
    ax.scatter(p[:, 0], p[:, 1], s=4, alpha=.5, c="tab:red")
    ax.set_xlim(-5, 5); ax.set_ylim(-5, 5); ax.set_aspect("equal")
    ax.set_title(f"reverse step {idx}")
    ax.grid(alpha=.2)
fig.suptitle("Reverse process: from N(0,I) back to the selected mode")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2d_reverse.png"), dpi=160)
plt.close(fig)

# ---- CFG sweep
fig, axes = plt.subplots(1, 4, figsize=(13, 3.4))
for ax, w in zip(axes, [0.0, 1.0, 3.0, 7.0]):
    lab = torch.full((500,), 3, dtype=torch.long)
    s = ddim(500, lab, steps=50, guidance=w, seed=2)
    ax.scatter(s[:, 0], s[:, 1], s=4, alpha=.45, c="tab:blue")
    ax.set_xlim(-5, 5); ax.set_ylim(-5, 5); ax.set_aspect("equal")
    ax.set_title(f"CFG w={w}")
    ax.grid(alpha=.2)
fig.suptitle("Classifier-free guidance: increasing w sharpens the selected mode")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2d_cfg.png"), dpi=160)
plt.close(fig)

# ---- all 8 modes
lab = torch.arange(K).repeat_interleave(200)
s = ddim(1600, lab, steps=50, guidance=2.0, seed=3)
fig, ax = plt.subplots(figsize=(5, 5))
ax.scatter(s[:, 0], s[:, 1], c=lab, s=5, cmap="tab10", alpha=.6)
ax.set_aspect("equal"); ax.set_xlim(-5, 5); ax.set_ylim(-5, 5)
ax.set_title("8 conditional modes (DDIM 50 steps, w=2.0)")
ax.grid(alpha=.2); fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2d_modes.png"), dpi=160)
plt.close(fig)
print("figures done")
