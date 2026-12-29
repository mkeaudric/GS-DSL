"""One-step scorer trained only on development IDs. No IDs or labels at inference."""
from collections import Counter
from math import log1p,gcd,exp
from .structure import diff, P
from statistics import median_low

def prime(z):
    return int(0<=z<len(P) and P[z])
def L(x):return log1p(abs(x))
def sig(x):return (x>0)-(x<0)

def candidates(a):
    a=tuple(a)
    d=diff(a);b=a[-1];n=len(a)
    e=diff(d)
    opts=dict.fromkeys([0,1,-1,2,3,b,b+1,b-1,n,n+1,b+d[-1],b+d[-1]+e[-1]])
    for v in (a,d):
        for q,_ in Counter(v).most_common(6):opts[q if v is a else b+q]=None
        for i in (1,2,3,4,5,6):
            opts[v[-i] if v is a else b+v[-i]]=None
        # Continuations observed after the same suffix.
        for j in range(1,min(len(v),14)):
            if v[-j-1]==v[-1]:opts[v[-j] if v is a else b+v[-j]]=None
    g=gcd(*d) or 1
    if min(d)>=0:
        for j in range(1,6):opts[b+j*g]=None
        for z in range(b+1,min(b+100,len(P))):
            if prime(z) and (z-b)%g==0:opts[z]=None;break
    opts[b+median_low(d)]=None
    opts[round(b+sum(d)/len(d))]=None
    out=list(opts)
    X=[[] for _ in out]
    for degree,v in enumerate((a,d,e)):
        count=Counter(v);freq=max(count.values())
        lo,hi=min(v),max(v);mid=median_low(v)
        base=(0,b,b+d[-1])[degree]
        l=len(v);step=gcd(*v) or 1
        lags={}
        for j in range(1,l+1):
            hit=sum(1 for i in range(j,l) if v[i]==v[i-j])
            k=0
            while k<l-j and v[-1-k]==v[-1-j-k]:k+=1
            lags.setdefault(v[-j],[]).append((j,hit,k))
        common=[len(count)/l,freq/l,L(hi-lo),int(lo>=0),int(lo>0),sum(prime(t) for t in v)/l]
        for x,ft in zip(out,X):
            y=x-base
            ls=lags.get(y,[])
            ft.extend(common)
            ft.extend([sig(y),L(y),int(y==0),int(y==1),int(y==v[-1]),count[y]/l,
                       count[y]/freq,ls[0][0] if ls else 40,
                       max((k for j,h,k in ls),default=0),
                       max((h/(l-j+2) for j,h,k in ls),default=0),
                       sum(k>=1 for j,h,k in ls),int(lo<=y<=hi),
                       L(y-mid),L(y-v[-1]),L(y)-L(mid),int(y%step==0),prime(y)])
            if degree==0:
                ft.extend([n,int(x==n),int(x==n+1),int(x==a[-1]+a[-2]),
                           int(x==a[-1]*2),int(x==a[-1]//2),
                           int(x==a[-1]+g),int(x==a[-1]+1),
                           int(x==a[-1]-1),int(x==a[-1]+d[-1])])
    return out,X

def train(examples):
    from sklearn.ensemble import HistGradientBoostingClassifier
    X=[];Y=[]
    for a,t in examples:
        opts,vec=candidates(a)
        X.extend(vec);Y.extend(int(q==t) for q in opts)
    clf=HistGradientBoostingClassifier(max_iter=75,max_leaf_nodes=10,learning_rate=.08,
         min_samples_leaf=30,l2_regularization=2.0,early_stopping=False,random_state=90419)
    clf.fit(X,Y)
    trees=[]
    for stage in clf._predictors:
        trees.append([[int(v['feature_idx']),float(v['num_threshold']),int(v['left']),int(v['right']),
                       float(v['value'])] for v in stage[0].nodes])
    model={'intercept':float(clf._baseline_prediction[0,0]),'trees':trees,
           'examples':len(examples),'rows':len(X),'positives':sum(Y)}
    for f,z in zip(X,clf.decision_function(X)):
        if abs(score(model,f)-z)>1e-8:raise ValueError('tree export mismatch')
    return model

def score(model,ft):
    val=model['intercept']
    for tree in model['trees']:
        j=0
        while True:
            f,t,l,r,w=tree[j]
            if not l:val+=w;break
            j=l if ft[f]<=t else r
    return val

def step(a,model):
    opts,X=candidates(a)
    s=[score(model,x) for x in X]
    j=max(range(len(s)),key=s.__getitem__)
    return opts[j],1/(1+exp(-s[j]))

def numeric(prefix,model):
    a=list(prefix)
    for k in range(10):
        value,conf=step(a,model)
        if k==0:first=conf
        a.append(value)
    return tuple(a[-10:]),first
