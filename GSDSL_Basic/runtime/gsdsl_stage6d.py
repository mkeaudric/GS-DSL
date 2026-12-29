"""6D: bounded exact inverse-transform synthesis. No held-out targets in search.
All series are ordinary generating functions (OGFs), indexed from zero.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import comb, isqrt
from fractions import Fraction as Q
from collections import deque
import argparse
from benchmark_tm import direct_cached,synth_cached
from benchmark_stage6 import valid
from gsdsl_stage6 import infer_recurrences,infer_jump,certify_equivalence,Recurrence,trim

TRANSFORMS=('sum','difference','binomial:1','binomial:2','binomial:-1','jump:2','jump:3','euler','square')

def mul(a,b,n=None):
    n=len(a)+len(b)-1 if n is None else n
    c=[0]*max(0,n)
    for i,x in enumerate(a):
        for j,y in enumerate(b[:max(0,n-i)]): c[i+j]+=x*y
    return tuple(c)

def compose(p,g,n):
    out=[0]*n
    for x in reversed(p):
        out=list(mul(out,g,n)); out[0]+=x
    return tuple(out)

@lru_cache(maxsize=128)
def jump_table(n,d):
    # coefficient of z^i in (z+z^d)^k
    return tuple(tuple(comb(k,(i-k)//(d-1)) if i>=k and (i-k)%(d-1)==0 and (i-k)//(d-1)<=k else 0 for k in range(i+1)) for i in range(n))

def div_exact(x,y):
    if not y or x%y: raise ValueError('not integral')
    return x//y

def forward(a,t):
    n=len(a)
    if not n:return ()
    if t=='sum':
        s=0; out=[]
        for x in a:s+=x;out.append(s)
        return tuple(out)
    if t=='difference':return (a[0],)+tuple(a[i]-a[i-1] for i in range(1,n))
    if t.startswith('binomial:'):
        c=int(t.split(':')[1]);return tuple(sum(comb(i,k)*c**(i-k)*a[k] for k in range(i+1)) for i in range(n))
    if t.startswith('jump:'):
        table=jump_table(n,int(t.split(':')[1]));return tuple(sum(x*y for x,y in zip(row,a)) for row in table)
    if t=='square':return mul(a,a,n)
    if t=='euler':
        # a[0]=1 sentinel, a[k] exponent of (1-z^k)^(-a[k]).
        if a[0]!=1:raise ValueError('Euler base must begin with 1')
        s=[0]*n
        for k in range(1,n):
            for j in range(k,n,k):s[j]+=k*a[k]
        b=[1]
        for i in range(1,n):b.append(div_exact(sum(s[j]*b[i-j] for j in range(1,i+1)),i))
        return tuple(b)
    raise ValueError(t)

def inverse(b,t):
    n=len(b)
    if not n:return ()
    if t=='sum':return forward(b,'difference')
    if t=='difference':return forward(b,'sum')
    if t.startswith('binomial:'):return forward(b,'binomial:'+str(-int(t.split(':')[1])))
    if t.startswith('jump:'):
        out=[]
        for i,row in enumerate(jump_table(n,int(t.split(':')[1]))):out.append(b[i]-sum(x*y for x,y in zip(row,out)))
        return tuple(out)
    if t=='square':
        if b[0]<=0 or isqrt(b[0])**2!=b[0]:raise ValueError('positive square constant required')
        a=[isqrt(b[0])]
        for i in range(1,n):a.append(div_exact(b[i]-sum(a[k]*a[i-k] for k in range(1,i)),2*a[0]))
        return tuple(a)
    if t=='euler':
        if b[0]!=1:raise ValueError('Euler output must begin with 1')
        s=[0]*n;a=[1]*n
        for i in range(1,n):
            s[i]=i*b[i]-sum(s[j]*b[i-j] for j in range(1,i))
            a[i]=div_exact(s[i]-sum(k*a[k] for k in range(1,i) if i%k==0),i)
        return tuple(a)
    raise ValueError(t)

@dataclass(frozen=True)
class Composite:
    path:tuple # outermost to innermost
    base:object
    family='composite'
    def terms(self,n):
        a=tuple(self.base.terms(n))
        for t in reversed(self.path):a=forward(a,t)
        return list(a)
    def text(self):return '\n'.join('transform '+t for t in self.path)+'\n'+self.base.text()
    def cost(self):return len(self.text().encode())
    def rational_gf(self):
        # exact symbolic transformation of known rational base; Euler not rational in general
        p,q=self.base.rational_gf()
        for t in reversed(self.path):p,q=gf_transform(p,q,t)
        return p,q

def gf_transform(p,q,t):
    if t=='sum':return trim(p),trim(mul(q,(1,-1)))
    if t=='difference':return trim(mul(p,(1,-1))),trim(q)
    if t=='square':return trim(mul(p,p)),trim(mul(q,q))
    if t.startswith('jump:'):
        d=int(t.split(':')[1]);g=(0,1)+(0,)*(d-2)+(1,)
        return trim(compose(p,g,(len(p)-1)*d+1)),trim(compose(q,g,(len(q)-1)*d+1))
    if t.startswith('binomial:'):
        # B(z)=1/(1-cz) A(z/(1-cz)); homogenize both to degree k.
        c=int(t.split(':')[1]); k=max(len(p)-1,len(q)-1)
        def hom(a):
            v=[0]*(k+1)
            for i,x in enumerate(a):
                for j in range(k-i+1):v[i+j]+=x*comb(k-i,j)*(-c)**j
            return tuple(v)
        return trim(hom(p)),trim(mul(hom(q),(1,-c)))
    raise ValueError('Euler transform has no general rational OGF guarantee')

def gf_terms(p,q,n):
    a=[]
    for i in range(n):a.append((Q(p[i] if i<len(p) else 0)-sum(q[j]*a[i-j] for j in range(1,min(i+1,len(q)))))/q[0])
    return a

def baseline(a,h=10):
    a=list(a);m=len(a)
    old=valid(synth_cached(a),m,h) if min(a)>=0 else []
    b=infer_recurrences(a);c=infer_jump(a,b)
    bv=valid(b,m,h);cv=valid(c,m,h)
    cand=old+bv+cv
    if not old and bv:
        eq=[(j,p) for j,p in cv if certify_equivalence(bv[0][0],j)]
        if eq:cand=eq+[(r,p) for r,p in cand if (r,p) not in eq]
    return cand

def base_candidates(a,algebraic=True):
    direct=sorted(direct_cached(list(a)),key=lambda r:(r.cost(),r.text())) if min(a)>=0 else []
    # Exact direct graph rules and algebraic inference. Keep two shortest per family.
    counts={};out=[]
    for r in direct:
        if counts.get(r.family,0)<2:out.append(r);counts[r.family]=counts.get(r.family,0)+1
    if algebraic:
        rec=infer_recurrences(a,max_order=6,max_degree=1)
        out.extend(rec)
        # GF-based jump construction avoids repeated full delayed-graph enumeration.
        from gsdsl_stage6 import jump_from_gf
        for r in rec:
            if r.family=='linear_Q':
                j=jump_from_gf(r)
                if j and certify_equivalence(r,j):out.append(j)
    return out

def search(a,h=10,depth=2,max_nodes=90,algebraic_depth=2):
    a=tuple(a);m=len(a);todo=deque([((),a)]);seen={((),a)};out=[];nodes=0;attempted=0
    while todo and nodes<max_nodes:
        path,b=todo.popleft()
        if path:
            nodes+=1
            for base in base_candidates(b,len(path)<=algebraic_depth):
                r=Composite(path,base)
                try:
                    if tuple(r.terms(m))!=a:continue
                    p=r.terms(m+h)[m:]
                    if len(p)==h and all(type(x)==int for x in p):out.append((r,p))
                except (ArithmeticError,ValueError,OverflowError):pass
        if len(path)>=depth:continue
        for t in TRANSFORMS:
            # Immediately cancelling transforms and trivial unchanged prefixes need not expand.
            if path and ((path[-1],t) in {('sum','difference'),('difference','sum'),('binomial:1','binomial:-1'),('binomial:-1','binomial:1')}):continue
            attempted+=1
            try:c=inverse(b,t)
            except (ArithmeticError,ValueError,OverflowError):continue
            if c==b or c==a:continue
            if max(abs(x).bit_length() for x in c)>max(abs(x).bit_length() for x in a)+8*m:continue
            assert forward(c,t)==b
            key=(path+(t,),c)
            if key not in seen:seen.add(key);todo.append(key)
    out.sort(key=lambda rp:(rp[0].cost(),len(rp[0].path),rp[0].text()))
    return out,dict(nodes=nodes,attempted=attempted,truncated=bool(todo))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--depth',type=int,default=2);p.add_argument('--horizon',type=int,default=10);p.add_argument('--top',type=int,default=5);args=p.parse_args()
    old=baseline(args.sequence,args.horizon);new,stats=search(args.sequence,args.horizon,args.depth)
    print('Search:',stats)
    print('Incumbent:',old[0][0].text() if old else 'none')
    for r,pred in new[:args.top]:
        print(r.text(),'\nnext:',pred)
        try:print('GF numerator and denominator (ascending):',r.rational_gf())
        except (AttributeError,ValueError):pass
