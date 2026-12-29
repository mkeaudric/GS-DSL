"""Structured program induction: radix transduction and Dirichlet convolution.
All templates compile to pre-existing range edges and register observations.
"""
from functools import lru_cache
from fractions import Fraction
from itertools import combinations_with_replacement
from gsdsl_stage7c import E,V,N,Graph,Edge,add,mul,evaluate
from gsdsl_stage7b import digits,arith
from gsdsl_stage7d import DOMAIN
from grammar86 import A,fit
from gsdsl_stage7e import norm

def solve_affine(x,y,t):
    # Exact two-feature solve against full constraints; no arbitrary free coefficients.
    dx=[a-x[0] for a in x];dy=[b-y[0] for b in y];dt=[z-t[0] for z in t]
    i=next((i for i,(a,b) in enumerate(zip(dx,dy)) if a or b),None)
    if i is None:return None
    j=next((j for j,(a,b) in enumerate(zip(dx,dy)) if dx[i]*b-dy[i]*a),None)
    if j is None:
        for v,k in ((dx,0),(dy,1)):
            z=next((z for z,a in enumerate(v) if a),None)
            if z is None:continue
            p=Fraction(dt[z],v[z])
            if p.denominator==1 and all(p*a==b for a,b in zip(v,dt)):
                u,w=(int(p),0) if k==0 else (0,int(p))
                break
        else:return None
    else:
        d=dx[i]*dy[j]-dx[j]*dy[i]
        u=Fraction(dt[i]*dy[j]-dt[j]*dy[i],d);w=Fraction(dx[i]*dt[j]-dx[j]*dt[i],d)
        if u.denominator!=1 or w.denominator!=1:return None
        u,w=int(u),int(w)
    c=t[0]-u*x[0]-w*y[0]
    if max(abs(u),abs(w))>32 or abs(c)>128:return None
    if all(u*a+w*b+c==z for a,b,z in zip(x,y,t)):return u,w,c

@lru_cache(maxsize=8)
def radix_features(m):
    out=[]
    for b in range(2,11):
        for B in (1,2,3,4,5,7,8,10,16):
            for off in range(6):
                for drop in (0,1):
                    x=[];y=[]
                    for n in range(m):
                        ds=digits(n+off,b)
                        if drop:ds=ds[:-1]
                        x.append(sum(d*B**i for i,d in enumerate(ds)));y.append(sum(B**i for i in range(len(ds))))
                    out.append((b,B,off,drop,tuple(x),tuple(y)))
    return tuple(out)

def radix_graph(b,B,off,drop,u,w,c):
    # At level n-1 clock emits a token for every digit of n+off.
    val=add(N,off+1);length=add(A('digitlen',val,b),-drop)
    d=E('mod',E('floor',V(0),E('pow',b,V(1))),b)
    obs=norm(mul(add(mul(u,d),w),E('pow',B,V(1))))
    seeds=(('A',(),1),)+tuple(('B',(off,i),1) for i in range(len(digits(off,b))-drop))
    return Graph(seeds,(Edge('A','A'),Edge('A','B',(val,V(0)),bounds=(0,length))), (('A',c),('B',obs)))

def radix(a,stats):
    out=[]
    for b,B,off,drop,x,y in radix_features(len(a)):
        stats['radix_templates']+=1
        p=solve_affine(x,y,a)
        if p is not None:out.append(radix_graph(b,B,off,drop,*p))
    return out[:24]

# Basis: classical arithmetic functions and simple powers, parity.
FUNS=('one','id','square','prime','phi','tau','sigma','mobius','oddpart','popcount')
def fun(f,n):
    return 1 if f=='one' else n if f=='id' else arith(f,n)
def fnexpr(f,x):
    return 1 if f=='one' else x if f=='id' else A(f,x)

@lru_cache(maxsize=8)
def convolution_features(m):
    rs=[]
    for f,g in combinations_with_replacement(FUNS,2):
        for off in (0,1,2,3):
            v=tuple(sum(fun(f,d)*fun(g,n//d) for d in range(1,n+1) if n%d==0) for n in range(off,off+m))
            rs.append((f,g,off,v))
    return tuple(rs)

def convolution(a,stats):
    out=[]
    for f,g,off,v in convolution_features(len(a)):
        stats['convolution_templates']+=1
        p=solve_affine(v,(0,)*len(v),a)
        if p is None:continue
        u,_,c=p
        # n at emission is upcoming output index + offset; d positive.
        n=add(N,off+1);d=V(0)
        obs=mul(u,fnexpr(f,V(1)),fnexpr(g,E('exact',V(0),V(1))))
        seeds=(('A',(),1),)+tuple(('B',(off,d),1) for d in range(1,off+1) if off%d==0)
        out.append(Graph(seeds,(Edge('A','A'),Edge('A','B',(n,d),guard=E('eq',E('mod',n,d),0),bounds=(1,add(n,1)))),(('A',c),('B',norm(obs)))))
    return out[:24]
