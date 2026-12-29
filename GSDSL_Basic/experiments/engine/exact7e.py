"""Certified modular rejection and projective CRT reconstruction; exact fallback."""
from math import gcd,isqrt,lcm
from collections import Counter
from gsdsl_stage6 import nullvector,hankel_rank
PRIMES=(1000000007,1000000009,998244353,1004535809,469762049)

def mod_rref(rows,k,p):
    a=[[x%p for x in row] for row in rows]; piv=[]
    for j in range(k):
        r=len(piv); i=next((i for i in range(r,len(a)) if a[i][j]),None)
        if i is None:continue
        a[i],a[r]=a[r],a[i]; inv=pow(a[r][j],-1,p);a[r]=[x*inv%p for x in a[r]]
        for i in range(len(a)):
            if i!=r and a[i][j]:
                v=a[i][j];a[i]=[(x-v*y)%p for x,y in zip(a[i],a[r])]
        piv.append(j)
    return a,piv

def reconstruct(x,M):
    """Return numerator/positive denominator with symmetric sqrt bound, or None."""
    B=isqrt((M-1)//2);r0,r1=M,x%M;t0,t1=0,1
    while abs(r1)>B:
        q=r0//r1;r0,r1=r1,r0-q*r1;t0,t1=t1,t0-q*t1
    if not t1:return None
    if t1<0:r1,t1=-r1,-t1
    if t1>B or gcd(r1,t1)!=1 or (r1-x*t1)%M:return None
    return r1,t1

class ExactBackend:
    def __init__(self):self.stats=Counter()
    def rank(self,a,size=None):
        s=min((len(a)+1)//2,size if size is not None else (len(a)+1)//2)
        if s<1:return 0
        rows=[a[i:i+s] for i in range(s)]
        if len(mod_rref(rows,s,PRIMES[0])[1])==s:
            self.stats['hankel_full_mod']+=1;return s
        self.stats['hankel_exact_fallback']+=1;return hankel_rank(a,size)
    def solve(self,rows,k):
        self.stats['systems']+=1;M=1;xs=None;free=None
        for p in PRIMES:
            a,piv=mod_rref(rows,k,p);rank=len(piv);self.stats['modular_passes']+=1
            if rank==k:self.stats['full_rank_reject']+=1;return None
            if rank!=k-1:continue
            f=next(j for j in range(k) if j not in piv)
            if free is None:free=f
            # Use a fixed projective coordinate. A bad prime can zero it.
            v=[0]*k;v[f]=1
            for i,j in enumerate(piv):v[j]=-a[i][f]%p
            if not v[free]:continue
            inv=pow(v[free],-1,p);v=[z*inv%p for z in v]
            if xs is None:xs=v;M=p
            else:
                inv=pow(M,-1,p);xs=[x+M*((z-x)*inv%p) for x,z in zip(xs,v)];M*=p
            q=[reconstruct(x,M) for x in xs]
            if any(z is None for z in q):continue
            d=lcm(*(z[1] for z in q));w=[z[0]*(d//z[1]) for z in q]
            # Modular rank k-1 is a lower bound over Q; a nonzero exact
            # null vector gives the upper bound, certifying nullity one.
            if not any(w) or any(sum(x*y for x,y in zip(row,w)) for row in rows):continue
            g=gcd(*w);w=[z//g for z in w]
            if next(z for z in reversed(w) if z)<0:w=[-z for z in w]
            self.stats['reconstructed']+=1
            if M!=p:self.stats['multi_prime']+=1
            return tuple(w)
        self.stats['exact_fallback']+=1;return nullvector(rows,k)
