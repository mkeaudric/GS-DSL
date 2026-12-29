"""Bounded sparse implicit polynomial recurrence discovery over Z.
Modular independence is a sound rejection filter; all accepted relations
are solved over Q, primitive-normalized, and replayed without held-out data.
Quadratic relations are executable only with one distinct integer root.
"""
from dataclasses import dataclass
from itertools import combinations, combinations_with_replacement
from math import isqrt
from collections import Counter
import argparse,json
from gsdsl_stage6 import nullvector
from gsdsl_stage6d import baseline
from gsdsl_stage6e import search,code_bits,gamma_bits

PRIME=1000003

def monomials(r,degree):
    # variables: index n, lagged terms a[n]...a[n+r] (last is next).
    k=r+2; out=[(0,)*k]
    for d in range(1,degree+1):
        for js in combinations_with_replacement(range(k),d):
            p=tuple(js.count(i) for i in range(k))
            if p[0]<=1 and p[-1]<=2:out.append(p)
    return tuple(out)

def ev(p,x):
    v=1
    for e,t in zip(p,x):
        if e:v*=t**e
    return v

def modular_basis(rows,p=PRIME):
    a=[list(map(lambda x:x%p,row)) for row in rows];k=0
    for j in range(len(a[0])):
        i=next((i for i in range(k,len(a)) if a[i][j]),None)
        if i is None:continue
        a[k],a[i]=a[i],a[k];v=pow(a[k][j],-1,p);a[k]=[x*v%p for x in a[k]]
        for i in range(k+1,len(a)):
            if a[i][j]:
                v=a[i][j];a[i]=[(x-v*y)%p for x,y in zip(a[i],a[k])]
        k+=1
        if k==len(a):break
    return tuple(tuple(row) for row in a[:k])

def independent(cols,p=PRIME):
    # Incremental elimination on short column vectors, no rational arithmetic.
    piv=[]
    for v in cols:
        w=list(v)
        for j,u in piv:
            c=w[j]
            if c:w=[(x-c*y)%p for x,y in zip(w,u)]
        j=next((j for j,x in enumerate(w) if x),None)
        if j is None:return False
        t=pow(w[j],-1,p);piv.append((j,[x*t%p for x in w]))
    return True

def roots(c0,c1,c2):
    if c2==0:
        if c1==0:raise ArithmeticError('singular or inconsistent relation')
        q,r=divmod(-c0,c1)
        if r:raise ArithmeticError('noninteger root')
        return (q,)
    D=c1*c1-4*c2*c0
    if D<0 or isqrt(D)**2!=D:raise ArithmeticError('no integer root')
    s=isqrt(D);out=set()
    for z in (-c1+s,-c1-s):
        q,r=divmod(z,2*c2)
        if not r:out.add(q)
    return tuple(sorted(out))

@dataclass(frozen=True)
class PolynomialRule:
    initial:tuple
    powers:tuple
    coeffs:tuple
    bit_limit:int=16384
    family='sparse_polynomial'
    @property
    def order(self):return len(self.initial)
    def step(self,n,past):
        c=[0,0,0]
        for e,v in zip(self.powers,self.coeffs):c[e[-1]]+=v*ev(e[:-1],(n,*past))
        rr=roots(*c)
        if len(rr)!=1:raise ArithmeticError('ambiguous or absent integer root')
        if rr[0].bit_length()>self.bit_limit:raise ArithmeticError('term bit limit')
        return rr[0]
    def terms(self,n):
        a=list(self.initial[:n]);r=self.order
        while len(a)<n:a.append(self.step(len(a)-r,a[-r:]))
        return a
    def text(self):
        names=['n']+[f'a[n+{i}]' for i in range(self.order+1)]
        s=[]
        for e,c in zip(self.powers,self.coeffs):
            t='*'.join(x+(f'^{p}' if p>1 else '') for x,p in zip(names,e) if p)
            s.append(str(c)+('*'+t if t else ''))
        return f'polynomial: initial {self.initial}\n'+ ' + '.join(s)+' = 0 (unique integer root)'
    def cost(self):return len(self.text().encode())

def discover(a,max_order=4,max_degree=3,max_support=4,extra=2,coeff_bits=64,bit_limit=16384):
    a=tuple(a);out=[];stats=Counter()
    if not a or any(type(x)!=int for x in a):raise ValueError('integer prefix required')
    if any(x.bit_length()>bit_limit for x in a):return [],{'oversize_prefix':1}
    for r in range(1,min(max_order,len(a)-extra-1)+1):
        degree=min(max_degree,2) if r>=3 else max_degree
        support=min(max_support,3) if r>=3 else max_support
        powers=monomials(r,degree);X=[(n,*a[n:n+r+1]) for n in range(len(a)-r)]
        rows=[[ev(e,x) for e in powers] for x in X]
        # remove identically zero columns (cannot belong to a minimal circuit of size >=2).
        active=[i for i in range(len(powers)) if any(row[i] for row in rows)]
        if not active:continue
        mod=modular_basis(rows);columns=list(zip(*mod)) if mod else [()]*len(powers)
        known=[]
        for k in range(2,min(support,len(X)-extra+1)+1):
            for ids in combinations(active,k):
                # Need a next-term monomial and genuine nonlinearity in sequence variables.
                if not any(powers[i][-1] for i in ids) or not any(sum(powers[i][1:])>=2 for i in ids):continue
                stats['supports']+=1
                S=frozenset(ids)
                if any(t<=S for t in known):stats['subsumed']+=1;continue
                if independent([columns[i] for i in ids]):stats['modular_rejected']+=1;continue
                stats['exact_solves']+=1
                v=nullvector([[row[i] for i in ids] for row in rows],k)
                if v is None or not all(v):continue
                known.append(S)
                if any(c.bit_length()>coeff_bits for c in v):continue
                rule=PolynomialRule(a[:r],tuple(powers[i] for i in ids),v,bit_limit)
                try:
                    if tuple(rule.terms(len(a)))!=a:continue
                except ArithmeticError:stats['nonexecutable']+=1;continue
                out.append(rule)
    return sorted(set(out),key=lambda x:(code_bits(x),x.text())),dict(stats)

def extend(prefix,h=10,depth=2,**kwargs):
    old,_=search(prefix,h,depth,incumbents=baseline(prefix,h));new=[];stats={}
    # Preserve incumbent policy for a coverage-only ablation.
    if not old:
        rules,stats=discover(prefix,**kwargs)
        for r in rules:
            try:new.append((r,r.terms(len(prefix)+h)[len(prefix):]))
            except ArithmeticError:stats['forecast_rejected']=stats.get('forecast_rejected',0)+1
    return old,new,stats

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sequence',nargs='+',type=int);p.add_argument('--horizon',type=int,default=10);p.add_argument('--depth',type=int,default=2);p.add_argument('--direct',action='store_true');p.add_argument('--max-order',type=int,default=4);p.add_argument('--max-support',type=int,default=4);a=p.parse_args()
    if a.direct:
        rules,stats=discover(a.sequence,max_order=a.max_order,max_support=a.max_support);rr=[]
        for r in rules:
            try:rr.append((r,r.terms(len(a.sequence)+a.horizon)[len(a.sequence):]))
            except ArithmeticError:pass
    else:
        old,new,stats=extend(a.sequence,a.horizon,a.depth,max_order=a.max_order,max_support=a.max_support);rr=old or new
    print(json.dumps(stats,indent=2))
    for r,pred in rr[:5]:print(code_bits(r),'bits\n'+r.text()+'\nnext:',pred)
