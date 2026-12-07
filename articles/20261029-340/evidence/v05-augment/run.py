import numpy as np, torch, torch.nn as nn
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split
import torchvision.transforms as T
from PIL import Image

torch.set_num_threads(2)
X,y=load_digits(return_X_y=True); X=(X/16.0).astype(np.float32).reshape(-1,1,8,8)
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=0.3,random_state=0,stratify=y)
rng=np.random.default_rng(42)
idx=rng.choice(len(Xtr),200,replace=False)
Xtr,ytr=Xtr[idx],ytr[idx]
Xtr_t=torch.tensor(Xtr); ytr_t=torch.tensor(ytr); Xte_t=torch.tensor(Xte); yte_t=torch.tensor(yte)
print("[data] train=200 test=%d" % len(Xte))

aug=T.Compose([T.RandomAffine(degrees=12,translate=(0.25,0.25),fill=0)])

class CNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.f=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
                             nn.Conv2d(16,32,3,padding=1),nn.ReLU(),nn.MaxPool2d(2),
                             nn.Flatten(),nn.Linear(32*2*2,10))
    def forward(self,x): return self.f(x)

def run(use_aug,seed):
    torch.manual_seed(seed); np.random.seed(seed)
    m=CNN(); opt=torch.optim.Adam(m.parameters(),lr=1e-3)
    for ep in range(60):
        m.train()
        perm=torch.randperm(len(Xtr_t))
        for i in range(0,len(Xtr_t),32):
            idx=perm[i:i+32]; xb=Xtr_t[idx]; yb=ytr_t[idx]
            if use_aug:
                xb=torch.stack([aug(Image.fromarray((img[0].numpy()*255).astype(np.uint8))).getdata if False else aug(torch.tensor(img)) for img in xb])
                # torchvision transforms accept tensors for RandomAffine
            xb=torch.tensor(xb) if isinstance(xb,np.ndarray) else xb
            opt.zero_grad(); loss=nn.functional.cross_entropy(m(xb),yb); loss.backward(); opt.step()
    m.eval()
    with torch.no_grad(): acc=(m(Xte_t).argmax(1)==yte_t).float().mean().item()
    return acc

for use in (False,True):
    accs=[run(use,s) for s in (0,1,2)]
    print("[result] %s: test_acc=%.1f%%  seeds=%s" % ("aug" if use else "no-aug", np.mean(accs)*100, [round(a*100,1) for a in accs]))
