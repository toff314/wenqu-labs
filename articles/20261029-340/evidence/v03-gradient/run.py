import numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

torch.set_num_threads(2); torch.manual_seed(0); np.random.seed(0)
X,y=load_digits(return_X_y=True); X=(X/16.0).astype(np.float32)
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=0.25,random_state=0,stratify=y)
Xtr=torch.tensor(Xtr); ytr=torch.tensor(ytr); Xte=torch.tensor(Xte); yte=torch.tensor(yte)

class Block(nn.Module):
    def __init__(self,d,residual):
        super().__init__(); self.residual=residual
        self.f=nn.Sequential(nn.Linear(d,d),nn.Tanh(),nn.Linear(d,d),nn.Tanh())
    def forward(self,x):
        return x+self.f(x) if self.residual else self.f(x)
class Net(nn.Module):
    def __init__(self,d=64,n=24,residual=False):
        super().__init__()
        self.inp=nn.Linear(64,d)
        self.blocks=nn.ModuleList([Block(d,residual) for _ in range(n)])
        self.out=nn.Linear(d,10)
    def forward(self,x):
        h=self.inp(x)
        for b in self.blocks: h=b(h)
        return self.out(h)

def grad_stats(model):
    model.zero_grad(); loss=nn.functional.cross_entropy(model(Xtr),ytr); loss.backward()
    norms=[p.grad.norm().item() for p in model.parameters() if p.grad is not None]
    first=model.inp.weight.grad.norm().item(); last=model.out.weight.grad.norm().item()
    return loss.item(), first, last, first/max(last,1e-12)

def train(model, epochs=40):
    torch.manual_seed(0)
    opt=torch.optim.Adam(model.parameters(),lr=1e-2)
    for ep in range(epochs):
        opt.zero_grad(); loss=nn.functional.cross_entropy(model(Xtr),ytr); loss.backward(); opt.step()
    with torch.no_grad():
        tr=(model(Xtr).argmax(1)==ytr).float().mean().item()
        te=(model(Xte).argmax(1)==yte).float().mean().item()
    return loss.item(),tr,te

print("[setup] 24 blocks x 2 layers, width 64, tanh, digits 8x8")
for res in (False,True):
    torch.manual_seed(1); m=Net(residual=res)
    loss,g1,gL,ratio=grad_stats(m)
    l,tr,te=train(m)
    print(f"[{'residual' if res else 'plain   '}] init_loss={loss:.3f} first_layer_grad={g1:.2e} last_layer_grad={gL:.2e} ratio={ratio:.2e}")
    print(f"[{'residual' if res else 'plain   '}] after 40 epochs: loss={l:.3f} train_acc={tr*100:.1f}% test_acc={te*100:.1f}%")

# depth sweep: gradient ratio vs depth
for n in (4,8,16,24,32):
    row=[]
    for res in (False,True):
        torch.manual_seed(2); m=Net(n=n,residual=res)
        _,_,_,r=grad_stats(m); row.append(r)
    print(f"[depth] n_blocks={n:2d}  plain_ratio={row[0]:.2e}  residual_ratio={row[1]:.2e}")
