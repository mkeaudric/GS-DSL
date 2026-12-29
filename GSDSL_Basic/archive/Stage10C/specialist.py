"""Candidates and their prefix-only features. Exactly one integer is selected."""
from collections import Counter,defaultdict
from math import gcd,log1p,isqrt
from statistics import median_low
from base.numeric import prime,L,sig,score
from base.structure import diff,P
from patterns import exact

FAMILIES=('latent','arithmetic','87','jump','86','algebra','graph','86E','conditional','polynomial','88x','89g')
def inputs(row):
    # Allow-list prevents any target, ID, runtime or status-derived correctness feature.
    return (row['prediction'] or [None])[0],tuple(v[0] for v in row.get('retrieved_forecasts',[])),(row.get('family') or '').split(':')[0]

def proposals(a,info):
    old,pool,family=info
    n=len(a);b=a[-1];d=diff(a);e=diff(d)
    g=gcd(*d) or 1
    c=dict.fromkeys([0,1,-1,2,3,4,5,b,b+1,b-1,n,n+1,n-1,b+d[-1],b+d[-1]+e[-1],2*b,b//2,b+a[-2]])
    if old is not None:c[old]=None
    c.update(dict.fromkeys(pool))
    for v,offset in ((a,0),(d,b),(e,b+d[-1])):
        for x,_ in Counter(v).most_common(6):c[offset+x]=None
        for j in range(1,min(10,len(v))+1):c[offset+v[-j]]=None
        for j in range(1,len(v)):
            if v[-j-1]==v[-1]:c[offset+v[-j]]=None
        c[offset+median_low(v)]=None
        c[offset+round(sum(v)/len(v))]=None
    for j in range(2,min(6,n//2)+1):
        c[2*a[-j]-a[-2*j]]=None
        c[b+a[-j]-a[-1-j]]=None
    if min(d)>=0:
        for j in range(1,8):c[b+j*g]=None
        if 0<=b<len(P) and sum(map(prime,a))>n//2:
            prime_opts=[i for i in range(b+1,min(b+250,len(P))) if P[i] and (i-b)%g==0]
            c.update(dict.fromkeys(prime_opts[:6]))
    if a[-2]:c[(b*b)//a[-2]]=None
    return list(c)

def lag_stats(v):
    n=len(v);table=defaultdict(list)
    for j in range(1,n+1):
        r=[int(v[i]==v[i-j]) for i in range(j,n)]
        streak=0
        for h in reversed(r):
            if not h:break
            streak+=1
        table[v[-j]].append((j,streak,sum(r)/(n-j+1),sum(r[-5:])/(min(5,n-j)+1)))
    return {x:[l[0][0],max(t[1] for t in l),max(t[2] for t in l),max(t[3] for t in l),
               sum(t[1]>=1 for t in l),sum(t[1]>=2 for t in l)] for x,l in table.items()}

def feature_rows(a,info):
    a=tuple(a);n=len(a);d=diff(a);e=diff(d);b=a[-1]
    old,pool,family=info
    opts=proposals(a,info);freq=Counter(pool)
    constant=[n,old is not None,len(pool),len(freq)]+[family==f for f in FAMILIES]
    X=[constant+[x==old,x in freq,freq[x]/max(1,len(pool)),x==n,x==n+1,x==n-1,x==b*2,x==b//2,
        x==b+a[-2],x==b+1,x==b-1,x==1,x==0,x==-1,prime(x),x==a[0],x==a[1]] for x in opts]
    for j,(v,offset) in enumerate(((a,0),(d,b),(e,b+d[-1]))):
        counts=Counter(v);l=len(v);lags=lag_stats(v)
        step=gcd(*v) or 1;lo=min(v);hi=max(v);mid=median_low(v);freqmax=max(counts.values())
        constant=[len(counts)/l,lo>=0,lo>0,hi<=0,L(hi-lo),freqmax/l,sum(prime(t) for t in v)/l,L(step),L(mid)]
        for x,r in zip(opts,X):
            y=x-offset
            r+=constant+[sig(y),L(y),y==0,y==1,y==v[-1],counts[y]/l,counts[y]/freqmax,
                  y%step==0,prime(y),lo<=y<=hi,L(y-mid),L(y-v[-1]),L(y)-L(mid),y<lo,y>hi,
                  sig(y-mid),sig(y-v[-1])]+lags.get(y,[40,0,0,0,0,0])
        if j==2:continue
        # Test the continuation at each lag against the lag's past reliability.
        evidence=defaultdict(list)
        for h in range(2,min(l//2,10)+1):
            gaps=[t-s for t,s in zip(v[h:],v)]
            guess=v[-h]+gaps[-h]
            hits=sum(y==z for y,z in zip(gaps[h:],gaps))
            evidence[guess].append((hits+0.2)/(len(gaps)-h+1))
        # Evidence from sparse arithmetic progressions and residue classes.
        supported=Counter();matches=Counter();maximum=Counter()
        for m in (2,3,4,5,6,7,8,9,10,11,12,16):
            table=Counter(t%m for t in v)
            for x in opts:
                rem=(x-offset)%m
                supported[x]+=int(rem in table)
                matches[x]+=table[rem]/l
                maximum[x]=max(maximum[x],table[rem]/l)
        for x,r in zip(opts,X):
            y=x-offset;w=evidence.get(y,())
            r.extend([len(w),max(w,default=0),supported[x],matches[x],maximum[x]])
    # Row starts, near-diagonals, and periodic positions. Only prefix data are used.
    for shift in (0,1,-1):
        prev=[a[j*(j+1)//2+shift] for j in range(1,9) if 0<=j*(j+1)//2+shift<n]
        for x,r in zip(opts,X):r.extend([prev.count(x)/len(prev),len(set(prev)),x==prev[-1]])
    return opts,X

def decide(a,info,incumbent,model,match,route):
    if match and match[1][1][0]!='radix_digits':
        return match[0],'catalog',None
    if route=='structure':return incumbent,'keep_structure',None
    opts,X=feature_rows(a,info)
    from array import array
    votes=[score(model,array("f",r)) for r in X]
    j=max(range(len(votes)),key=votes.__getitem__)
    if incumbent is None:return opts[j],'missing',None
    if incumbent==opts[j]:return incumbent,'agree',0.
    margin=votes[j]-votes[opts.index(incumbent)] if incumbent in opts else 99.
    # Conservative threshold on an existing program, free choice on the numeric branch.
    if route=='numeric':return opts[j],'numeric',margin
    if margin>0.65:return opts[j],'rerank',margin
    return incumbent,'keep_rank',margin
