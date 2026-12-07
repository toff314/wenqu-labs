import numpy as np, torch, torch.nn as nn

torch.set_num_threads(2)
S=16
patterns = {
 0: np.array([[1,1,1],[0,0,0],[0,0,0]],float),  # horizontal
 1: np.array([[1,0,0],[1,0,0],[1,0,0]],float),  # vertical
 2: np.array([[1,0,0],[0,1,0],[0,0,1]],float),  # diagonal
}
def make(y, top, left):
    img=np.zeros((S,S),float); img[top:top+3,left:left+3]=patterns[y]; return img
def dataset(positions):
    X=[];Y=[]
    for y in patterns:
        for (t,l) in positions:
            X.append(make(y,t,l)); Y.append(y)
    return np.array(X)[:,None], np.array(Y)

center=[(6,6)]                       # 每个类只有 1 张训练图
near=[(t,l) for t in range(5,8) for l in range(5,8)]
far=[(t,l) for t in range(0,14) for l in range(0,14) if abs(t-6)>2 or abs(l-6)>2]
Xtr,Ytr=dataset(center); Xte,Yte=dataset(far)
print("[data] train", Xtr.shape, "test", Xte.shape, "(train only centered; test all far positions)")

class MLP(nn.Module):
    def __init__(self):
        super().__init__(); self.f=nn.Sequential(nn.Flatten(),nn.Linear(256,128),nn.ReLU(),nn.Linear(128,3))
    def forward(self,x): return self.f(x)
class CNNGlobal(nn.Module):
    def __init__(self):
        super().__init__(); self.c=nn.Conv2d(1,8,3,padding=1); self.f=nn.Linear(8,3)
    def forward(self,x):
        h=torch.relu(self.c(x)); h=h.amax(dim=(2,3)); return self.f(h)
class CNNFlatten(nn.Module):
    def __init__(self):
        super().__init__(); self.c=nn.Conv2d(1,8,3,padding=1); self.f=nn.Linear(8*S*S,3)
    def forward(self,x):
        h=torch.relu(self.c(x)); return self.f(h.flatten(1))

def train(model, seed):
    torch.manual_seed(seed); np.random.seed(seed)
    opt=torch.optim.Adam(model.parameters(),lr=0.01)
    xb=torch.tensor(Xtr,dtype=torch.float32); yb=torch.tensor(Ytr)
    for _ in range(300):
        opt.zero_grad(); loss=nn.functional.cross_entropy(model(xb),yb); loss.backward(); opt.step()
    with torch.no_grad():
        pred=model(torch.tensor(Xte,dtype=torch.float32)).argmax(1).numpy()
    return (pred==Yte).mean()

for name,ctor in [("MLP(flatten 256)",MLP),("CNN+global max-pool",CNNGlobal),("CNN+flatten",CNNFlatten)]:
    accs=[train(ctor(),s) for s in range(3)]
    n=sum(p.numel() for p in ctor().parameters())
    print(f"[result] {name:20s} params={n:6d}  test_acc={np.mean(accs)*100:5.1f}%  (seeds {[round(a*100,1) for a in accs]})")
