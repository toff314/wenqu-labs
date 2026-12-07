import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

torch.set_num_threads(2); torch.manual_seed(0); np.random.seed(0)
X,y=load_digits(return_X_y=True); X=(X/16.0).astype(np.float32).reshape(-1,1,8,8)
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=0.3,random_state=0,stratify=y)
Xtr=torch.tensor(Xtr);ytr=torch.tensor(ytr);Xte=torch.tensor(Xte);yte=torch.tensor(yte)

class Emb(nn.Module):
    def __init__(self,d=16):
        super().__init__()
        self.c=nn.Sequential(nn.Conv2d(1,16,3,padding=1),nn.ReLU(),nn.Conv2d(16,32,3,padding=1),nn.ReLU())
        self.f=nn.Linear(32,d)
    def forward(self,x):
        h=self.c(x).mean(dim=(2,3))
        return F.normalize(self.f(h),dim=1)

def batch_hard_triplet(emb,y,margin=0.5):
    d=torch.cdist(emb,emb,p=2)
    same=(y[:,None]==y[None,:]); eye=torch.eye(len(y),dtype=torch.bool)
    pos=d.masked_fill(~same|eye, -1e9).max(1).values
    neg=d.masked_fill(same, 1e9).min(1).values
    return F.relu(pos-neg+margin).mean()

def evaluate(m):
    m.eval()
    with torch.no_grad(): e=m(Xte)
    d=torch.cdist(e,e)
    same=(yte[:,None]==yte[None,:]); eye=torch.eye(len(yte),dtype=torch.bool)
    intra=d.masked_fill(~same|eye,float('nan'))
    inter=d.masked_fill(same,float('nan'))
    intra_m=np.nanmean(intra.numpy()); inter_m=np.nanmean(inter.numpy())
    d2=d.clone(); d2.fill_diagonal_(1e9)
    nn_idx=d2.argmin(1); acc=(yte[nn_idx]==yte).float().mean().item()
    return intra_m, inter_m, acc

torch.manual_seed(0); model=Emb()
b_i,b_e,b_a=evaluate(model)
print("[before] intra=%.3f inter=%.3f 1nn_acc=%.1f%%" % (b_i,b_e,b_a*100))

opt=torch.optim.Adam(model.parameters(),lr=1e-3)
for ep in range(40):
    perm=torch.randperm(len(Xtr)); model.train()
    tot=0
    for i in range(0,len(Xtr),128):
        idx=perm[i:i+128]
        if len(idx)<8: continue
        opt.zero_grad(); loss=batch_hard_triplet(model(Xtr[idx]),ytr[idx]); loss.backward(); opt.step(); tot+=loss.item()
    if ep in (0,9,19,39):
        i_,e_,a_=evaluate(model)
        print("[epoch %2d] loss=%.4f intra=%.3f inter=%.3f gap=%.3f 1nn_acc=%.1f%%" % (ep,tot/(len(Xtr)//128),i_,e_,e_-i_,a_*100))

a_i,a_e,a_a=evaluate(model)
print("[after ] intra=%.3f inter=%.3f 1nn_acc=%.1f%%" % (a_i,a_e,a_a*100))
print("[ratio ] inter/intra before=%.2f after=%.2f" % (b_e/b_i, a_e/a_i))
