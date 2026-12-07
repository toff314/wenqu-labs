import json, numpy as np
exec(open('mlp.py').read().split('if __name__')[0])

def train2(hidden=128, epochs=8, lr=1e-3, weight_decay=0.0, dropout=0.0, seed=42, batch=64):
    rng=np.random.default_rng(seed)
    W1=(rng.standard_normal((dim_in,hidden))*np.sqrt(2.0/dim_in)).astype(np.float32); b1=np.zeros(hidden,np.float32)
    W2=(rng.standard_normal((hidden,dim_out))*np.sqrt(2.0/hidden)).astype(np.float32); b2=np.zeros(dim_out,np.float32)
    P={'W1':W1,'b1':b1,'W2':W2,'b2':b2}
    m={k:np.zeros_like(v) for k,v in P.items()}; v={k:np.zeros_like(x) for k,x in P.items()}
    b1m,b2m,eps=0.9,0.999,1e-8; step=0
    hist=[]
    for ep in range(1,epochs+1):
        perm=rng.permutation(N); tot=0; cor=0
        for s in range(0,N,batch):
            idx=perm[s:s+batch]; Xb=Xtr[idx]; yb=ytr[idx]; mb=len(idx)
            Z1=Xb@W1+b1; A1=np.maximum(Z1,0)
            if dropout>0:
                mask=(rng.random(A1.shape)>dropout).astype(np.float32)/(1-dropout)
                A1=A1*mask
            Z2=A1@W2+b2
            Z=Z2-Z2.max(1,keepdims=True); E=np.exp(Z); Pr=E/E.sum(1,keepdims=True)
            tot+=float(-np.log(Pr[np.arange(mb),yb]+1e-12).mean())*mb; cor+=int((Pr.argmax(1)==yb).sum())
            Y=one_hot(yb,dim_out); dZ2=(Pr-Y)/mb
            gW2=A1.T@dZ2; gb2=dZ2.sum(0); dA1=dZ2@W2.T
            if dropout>0: dA1=dA1*mask
            dZ1=dA1*(Z1>0); gW1=Xb.T@dZ1; gb1=dZ1.sum(0)
            if weight_decay>0:
                gW1=gW1+weight_decay*W1; gW2=gW2+weight_decay*W2
            G={'W1':gW1,'b1':gb1,'W2':gW2,'b2':gb2}; step+=1
            for k in P:
                m[k]=b1m*m[k]+(1-b1m)*G[k]; v[k]=b2m*v[k]+(1-b2m)*(G[k]**2)
                P[k]-=lr*(m[k]/(1-b1m**step))/(np.sqrt(v[k]/(1-b2m**step))+eps)
        # eval
        Z1=Xte@W1+b1; A1=np.maximum(Z1,0); Z2=A1@W2+b2; Z=Z2-Z2.max(1,keepdims=True); E=np.exp(Z); Pr=E/E.sum(1,keepdims=True)
        ta=float((Pr.argmax(1)==yte).mean())
        Z1t=Xtr@W1+b1; A1t=np.maximum(Z1t,0); Z2t=A1t@W2+b2; Zt=Z2t-Z2t.max(1,keepdims=True); Et=np.exp(Zt); Pt=Et/Et.sum(1,keepdims=True)
        tra=float((Pt.argmax(1)==ytr).mean())
        hist.append({'epoch':ep,'train_loss':tot/N,'train_acc':tra,'test_acc':ta})
        print(f"h={hidden} wd={weight_decay} do={dropout} ep{ep} train={tra:.4f} test={ta:.4f}",flush=True)
    return {'hidden':hidden,'weight_decay':weight_decay,'dropout':dropout,'params':sum(x.size for x in P.values()),'hist':hist}

res={}
print("=== hidden sweep ===")
res['sweep']=[train2(hidden=h,epochs=5) for h in [16,64,128,512]]
print("=== regularization ===")
res['base']=train2(hidden=128,epochs=10,weight_decay=0.0,dropout=0.0)
res['l2']=train2(hidden=128,epochs=10,weight_decay=1e-3,dropout=0.0)
res['dropout']=train2(hidden=128,epochs=10,weight_decay=0.0,dropout=0.2)
json.dump(res,open('experiments.json','w'),indent=2)
print("done")
