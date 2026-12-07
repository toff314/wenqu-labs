from sklearn.datasets import fetch_20newsgroups
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
import numpy as np
POS="comp.graphics"; PREVALENCE=0.005
train=fetch_20newsgroups(subset="train", remove=("headers","footers","quotes"))
test=fetch_20newsgroups(subset="test", remove=("headers","footers","quotes"))
ytr=np.array([1 if train.target_names[i]==POS else 0 for i in train.target]); yte=np.array([1 if test.target_names[i]==POS else 0 for i in test.target])
def subsample(y,prevalence,seed=42):
    rng=np.random.RandomState(seed); pos=np.where(y==1)[0]; neg=np.where(y==0)[0]
    n_pos=max(10,int(len(neg)*prevalence/(1-prevalence)))
    keep=rng.choice(pos,size=min(n_pos,len(pos)),replace=False)
    return np.sort(np.concatenate([keep,neg]))
tr=subsample(ytr,PREVALENCE); te=subsample(yte,PREVALENCE,seed=7)
Xtr=[train.data[i] for i in tr]; Xte=[test.data[i] for i in te]; yt=ytr[tr]; ye=yte[te]
vec=TfidfVectorizer(max_features=20000,min_df=2,stop_words="english")
A=vec.fit_transform(Xtr); B=vec.transform(Xte)
for desc, kw in [("default(None)",{}),("balanced",{"class_weight":"balanced"})]:
    clf=LogisticRegression(max_iter=1000,C=1.0,**kw); clf.fit(A,yt)
    p=clf.predict(B); tn,fp,fn,tp=confusion_matrix(ye,p).ravel()
    print(desc, dict(TP=int(tp),FP=int(fp),FN=int(fn),TN=int(tn),acc=round(accuracy_score(ye,p),4),P=round(precision_score(ye,p,zero_division=0),4),R=round(recall_score(ye,p,zero_division=0),4),F1=round(f1_score(ye,p),4)))
