import numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
import torchvision.transforms as T
torch.set_num_threads(2)
X,y=load_digits(return_X_y=True); X=(X/16.0).astype(np.float32).reshape(-1,1,8,8)
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=0.3,random_state=0,stratify=y)
class CNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.f=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),nn.Conv2d(16,32,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),nn.Flatten(),nn.Linear(32*2*2,10))
    def forward(self,x): return self.f(x)
def run(n_train,aug,seed,epochs=80):
    rng=np.random.default_rng(42); idx=rng.choice(len(Xtr),n_train,replace=False)
    xb_all=torch.tensor(Xtr[idx]); yb_all=torch.tensor(ytr[idx]); Xte_t=torch.tensor(Xte); yte_t=torch.tensor(yte)
    torch.manual_seed(seed)
    m=CNN(); opt=torch.optim.Adam(m.parameters(),lr=1e-3)
    for ep in range(epochs):
        perm=torch.randperm(len(xb_all))
        for i in range(0,len(xb_all),32):
            j=perm[i:i+32]; xb=xb_all[j]; yb=yb_all[j]
            if aug is not None: xb=aug(xb)
            opt.zero_grad(); loss=nn.functional.cross_entropy(m(xb),yb); loss.backward(); opt.step()
    m.eval()
    with torch.no_grad(): return (m(Xte_t).argmax(1)==yte_t).float().mean().item()
augs={
 "none":None,
 "shift1":T.RandomAffine(0,translate=(1/8,1/8)),
 "shift2":T.RandomAffine(0,translate=(2/8,2/8)),
 "rot8":T.RandomAffine(8),
 "rot8+shift1":T.RandomAffine(8,translate=(1/8,1/8)),
 "rot12+shift1":T.RandomAffine(12,translate=(1/8,1/8)),
}
for n in (100,200):
  for name,a in augs.items():
    accs=[run(n,a,s) for s in (0,1,2)]
    print(f"n={n:3d} {name:14s} {np.mean(accs)*100:5.1f}%  {[round(x*100,1) for x in accs]}")
