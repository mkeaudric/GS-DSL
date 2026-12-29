"""Forecast reranking, Python standard library only. Never supply unseen terms."""
from collections import Counter
from math import log1p, gcd

def diff(x):
    return [b-a for a,b in zip(x,x[1:])]

def features(prefix, forecasts, incumbent):
    """Candidates are distinct ten-term continuations. Order has no meaning."""
    a=list(prefix)
    c=[tuple(p) for p in forecasts]
    old=tuple(incumbent)
    if not (len(a) in (15,25) and old in c and len(c)==len(set(c)) and all(len(p)==10 for p in c)):
        raise ValueError("Invalid forecast pool")
    votes=[Counter(col) for col in zip(*c)]
    past=[a]
    for _ in range(4): past.append(diff(past[-1]))
    stats=[]
    for x in past:
        s=set(x)
        stats.append((s,max(map(abs,x)),sum(map(abs,x))/len(x),gcd(*x)))
    def L(v): return log1p(abs(v))
    def one(p):
        support=[votes[j][v]/len(c) for j,v in enumerate(p)]
        v=[int(p==old),len(a),len(c),len(votes[0]),support[0],sum(support)/10,
           min(support),sum(b==d for b,d in zip(p,old)),len(set(p)),len(set(a))]
        x=a+list(p)
        for j,(known,m,avg,g) in enumerate(stats):
            y=x[-10:]
            last=x[-11]
            v.extend([L(m),L(max(map(abs,y)))-L(m),L(y[0])-L(avg),
                      L(sum(map(abs,y))/10)-L(avg),L(y[0]-last)-L(avg),
                      sum(t in known for t in y),int(y[0] in known),
                      sum(t==0 for t in y),sum(t<0 for t in y),
                      sum(b*d<0 for b,d in zip(x[-11:],y)),len(set(y)),
                      sum(t%g==0 for t in y) if g>1 else -1,
                      int(min(known)<=y[0]<=max(known)),sum(min(known)<=t<=max(known) for t in y)])
            if j<2:
                for k in range(1, min(11,len(a)-4)):
                    v.append(sum(b==d for b,d in zip(y,x[-10-k:len(x)-k])))
                v.append(max(sum(b==d for b,d in zip(y,x[-10-k:len(x)-k])) for k in range(1,len(x)-9)))
                for k in (2,3,5,10):
                    v.append(sum((b-d)%k==0 for b,d in zip(y,x[-10-k:len(x)-k])))
            x=diff(x)
        return v
    return [one(p) for p in c]

def score(model, vector):
    # The constant intercept and positive common learning rate do not change argmax.
    score=0.
    for tree in model['trees']:
        i=0
        while True:
            f,t,left,right,value=tree[i]
            if left==-1:
                score+=value
                break
            i=left if vector[f]<=t else right
    return score

def select(prefix, forecasts, incumbent, model):
    if not forecasts or incumbent is None: return incumbent
    if len(forecasts)==1: return incumbent
    rows=features(prefix,forecasts,incumbent)
    # Use IEEE float32 to match the sklearn tree interface.
    from array import array
    values=[score(model,array('f',row)) for row in rows]
    return list(max(zip(values, forecasts),key=lambda z:(z[0],tuple(z[1])==tuple(incumbent),tuple(z[1])))[1])
