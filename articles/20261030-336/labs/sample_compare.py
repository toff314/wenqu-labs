import importlib.util, os, time, torch, numpy as np
spec = importlib.util.spec_from_file_location("m", os.path.join(os.path.dirname(__file__), "train_diffusion.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
model = m.TinyUNet(); model.load_state_dict(torch.load(os.path.join(m.OUT, "tiny_unet_mnist.pt"), map_location="cpu")); model.eval()

def timed(fn, *a, **k):
    t0=time.time(); out=fn(*a, **k); return out, time.time()-t0

# conditional DDIM different steps, w=1.0
for steps in [50, 100, 200, 500]:
    lab = torch.arange(10).repeat_interleave(2)
    t0=time.time(); s=m.ddim_sample(model, 20, labels=lab, steps=steps, guidance=1.0, seed=2); dt=time.time()-t0
    m.save_grid(s, os.path.join(m.FIG, f"fig_ddim_s{steps}.png"), nrow=10, title=f"DDIM {steps} steps, w=1.0")
    print(f"DDIM {steps} steps: {dt:.2f}s")

# conditional DDPM 1000
lab = torch.arange(10).repeat_interleave(2)
t0=time.time(); s=m.ddpm_sample(model, 20, labels=lab, seed=2); dt=time.time()-t0
m.save_grid(s, os.path.join(m.FIG, "fig_ddpm_cond.png"), nrow=10, title="DDPM 1000 steps, conditional")
print(f"DDPM cond: {dt:.2f}s")

# CFG at 200-step DDIM on digit 3
for w in [0.0, 1.0, 2.0, 3.0, 5.0, 7.0]:
    lab=torch.full((10,),3,dtype=torch.long)
    s=m.ddim_sample(model,10,labels=lab,steps=200,guidance=w,seed=3)
    m.save_grid(s, os.path.join(m.FIG, f"fig_cfg200_w{int(w)}.png"), nrow=10, title=f"DDIM 200 steps, CFG w={w}")
    print("cfg", w, "done")
