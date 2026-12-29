"""GS-DSL 6B/6C. Exact inference over Q; nonnegative integer delayed graphs.
No external dependencies. Finite-prefix fit is not a proof of the unknown source.
Matrices in this module act on column vectors (destination, source).
"""
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from math import gcd, lcm
import argparse
import json
from collections import defaultdict


def rref(rows, cols):
    a=[[Q(x) for x in row] for row in rows]; piv=[]
    for j in range(cols):
        i=next((i for i in range(len(piv),len(a)) if a[i][j]),None)
        if i is None: continue
        k=len(piv); a[k],a[i]=a[i],a[k]; v=a[k][j]
        a[k]=[x/v for x in a[k]]
        for i in range(len(a)):
            if i!=k and a[i][j]:
                v=a[i][j]; a[i]=[x-v*y for x,y in zip(a[i],a[k])]
        piv.append(j)
    return a,piv


def hankel_rank(a, size=None):
    """Exact finite Hankel rank; lower bound on infinite rank for a true source."""
    size=min((len(a)+1)//2,size if size is not None else (len(a)+1)//2)
    if size<1: return 0
    return len(rref([a[i:i+size] for i in range(size)],size)[1])


def nullvector(rows, cols):
    a,piv=rref(rows,cols)
    free=[j for j in range(cols) if j not in piv]
    if len(free)!=1: return None
    v=[Q(0)]*cols; v[free[0]]=Q(1)
    for i,j in enumerate(piv): v[j]=-a[i][free[0]]
    den=lcm(*(x.denominator for x in v)); v=[int(x*den) for x in v]
    g=gcd(*v); v=[x//g for x in v]
    if next(x for x in reversed(v) if x)<0: v=[-x for x in v]
    return tuple(v)


def poly(p,n):
    v=0
    for c in reversed(p): v=v*n+c
    return v


def bits(x):
    x=Q(x); return 2+2*abs(x.numerator).bit_length()+2*x.denominator.bit_length()

@dataclass(frozen=True)
class Recurrence:
    # sum_j p_j(n) a_(n+j)=0; initial terms length r
    polys: tuple
    initial: tuple
    @property
    def family(self): return 'linear_Q' if all(len(p)==1 for p in self.polys) else 'p_recursive'
    @property
    def order(self): return len(self.initial)
    def terms(self,n):
        a=list(self.initial[:n]); r=self.order
        while len(a)<n:
            k=len(a)-r; den=poly(self.polys[-1],k)
            if not den: raise ArithmeticError('singular leading coefficient')
            v=Q(-sum(poly(p,k)*a[k+j] for j,p in enumerate(self.polys[:-1])),den)
            if v.denominator!=1: raise ArithmeticError('noninteger output')
            a.append(int(v))
        return a
    def text(self):
        return f'{self.family}: initial {self.initial}\n'+ ' + '.join(f'{p} * a[n+{j}]' for j,p in enumerate(self.polys))+' = 0 (polynomial coefficients ascending in n)'
    def cost(self): return 12+sum(bits(x) for p in self.polys for x in p)+sum(bits(x) for x in self.initial)
    def realization(self):
        if self.family!='linear_Q': raise ValueError('not constant-coefficient')
        r=self.order; c=[Q(-p[0],self.polys[-1][0]) for p in self.polys[:-1]]
        M=tuple(tuple(Q(int(j==i+1)) for j in range(r)) if i<r-1 else tuple(c) for i in range(r))
        return M,tuple(map(Q,self.initial)),(Q(1),)+(Q(0),)*(r-1)
    def minimal_linear_dimension(self):
        """For this known recurrence, r initial shifts bound infinite rank by r.
        Full rank r of the leading r-by-r Hankel block certifies minimality.
        Otherwise report None (zero sequence is dimension zero)."""
        if self.family!='linear_Q': return None
        if not any(self.initial): return 0
        r=self.order
        return r if hankel_rank(self.terms(2*r-1),r)==r else None
    def rational_gf(self):
        if self.family!='linear_Q': raise ValueError('not constant-coefficient')
        c=[Q(-p[0],self.polys[-1][0]) for p in reversed(self.polys[:-1])]
        q=(Q(1),)+tuple(-x for x in c)
        p=tuple(sum(q[j]*self.initial[i-j] for j in range(i+1)) for i in range(self.order))
        return trim(p),trim(q)


def trim(p):
    p=list(p)
    while len(p)>1 and not p[-1]: p.pop()
    return tuple(p)


def infer_recurrences(a,max_order=8,max_degree=2,extra=2,*,solver=nullvector,ranker=hankel_rank):
    """Unique homogeneous coefficient vector, with >=extra surplus equations.
    All coefficients normalized to primitive integers. No free parameter fitting."""
    a=tuple(a); out=[]; m=len(a)
    if not a: return out
    if all(x==0 for x in a):
        return [Recurrence(((0,),(1,)),(0,))]
    lower=ranker(a)
    # increasing parameter count, with a bounded order and degree
    settings=sorted(( (r+1)*(d+1),r,d) for r in range(1,max_order+1) for d in range(max_degree+1) if m-r>= (r+1)*(d+1)-1+extra)
    for cols,r,d in settings:
        # higher orders of already found constant recurrence are unnecessary
        if d==0 and (r<lower or any(x.family=='linear_Q' for x in out)): continue
        if d>0 and r>4: continue
        # If lower/equal order linear already exists, nonconstant candidates are redundant for this prototype.
        if d>0 and any(x.family=='linear_Q' and x.order<=r for x in out): continue
        rows=[[a[n+j]*n**k for j in range(r+1) for k in range(d+1)] for n in range(m-r)]
        v=solver(rows,cols)
        if v is None: continue
        p=tuple(trim(v[j*(d+1):(j+1)*(d+1)]) for j in range(r+1))
        if not any(p[-1]) or (d and max(map(len,p))<d+1): continue
        rule=Recurrence(p,a[:r])
        try:
            if rule.terms(m)==list(a): out.append(rule)
        except ArithmeticError: pass
    return sorted(set(out),key=lambda r:(r.cost(),r.text()))

@dataclass(frozen=True)
class Jump:
    # matrices[d-1][target][source]; mu_n=sum_d M_d mu_(n-d), mu_0=initial
    matrices: tuple
    initial: tuple
    observe: tuple
    family='jump_N'
    @property
    def dim(self): return len(self.initial)
    @property
    def delay(self): return len(self.matrices)
    def terms(self,n):
        if n<=0: return []
        v=[self.initial]; out=[sum(x*y for x,y in zip(self.initial,self.observe))]
        for k in range(1,n):
            u=tuple(sum(M[i][j]*v[k-d][j] for d,M in enumerate(self.matrices,1) if d<=k for j in range(self.dim)) for i in range(self.dim))
            v.append(u); out.append(sum(x*y for x,y in zip(u,self.observe)))
        return out
    def text(self):
        lines=[f'start {x} as {i}' for i,x in enumerate(self.initial) if x]
        lines += [f'at {j}: emit {i} * {x} after {d}' for d,M in enumerate(self.matrices,1) for i,row in enumerate(M) for j,x in enumerate(row) if x]
        return '\n'.join(lines+['observe '+str(self.observe)])
    def cost(self):
        return 12+bits(self.dim)+bits(self.delay)+sum(bits(x) for x in self.initial+self.observe)+sum(2+bits(d)+bits(i)+bits(j)+bits(x) for d,M in enumerate(self.matrices,1) for i,row in enumerate(M) for j,x in enumerate(row) if x)
    def dimension_bound(self): return self.dim*self.delay


def jump_from_gf(rule):
    """Construct nonnegative integer jump realization for P(z)/(1-sum c_j z^j).
    For P nonnegative, emit delayed seeds from a one-shot source, plus main loop.
    This condition is sufficient, not necessary for positive realization."""
    P,Qp=rule.rational_gf(); c=tuple(-x for x in Qp[1:])
    if any(x<0 or x.denominator!=1 for x in P+c): return None
    d=max(1,len(c),len(P)-1); c=tuple(map(int,c)); p=tuple(map(int,P))
    if len(p)==1:
        return Jump(tuple(((c[j] if j<len(c) else 0,),) for j in range(d)),(p[0],),(1,))
    return Jump(tuple(((c[j] if j<len(c) else 0,p[j+1] if j+1<len(p) else 0),(0,0)) for j in range(d)),(p[0],1),(1,0))


def certify_equivalence(rec,jump):
    """Cayley-Hamilton: equal first r+dD terms => two known models equal forever.
    Does NOT certify agreement with unknown data generator."""
    if rec.family!='linear_Q': return False
    b=rec.order+jump.dimension_bound()
    try: return rec.terms(b)==jump.terms(b)
    except ArithmeticError: return False

@lru_cache(maxsize=8)
def jump_index(n):
    """Exhaustive restricted class: 1-2 states, max jump 1-2, binary edges,
    unit axiom at state 0, binary nonzero observation. Ordinary graphs and
    scalar jumps allow edge weights 0..3; 2-state delayed graphs use 0..1.
    Exact prefix index; no held-out data. Not exhaustive over all positive graphs."""
    result=defaultdict(list)
    for s,D in product((1,2),repeat=2):
        for flat in product(range(4) if (D==1 or s==1) else range(2),repeat=s*s*D):
            M=tuple(tuple(tuple(flat[d*s*s+i*s+j] for j in range(s)) for i in range(s)) for d in range(D))
            if D>1 and not any(flat[-s*s:]): continue
            for w in product((0,1),repeat=s):
                if not any(w): continue
                r=Jump(M,(1,)+(0,)*(s-1),w)
                result[tuple(r.terms(n))].append(r)
    return {a:tuple(sorted(rs,key=lambda r:(r.cost(),r.text()))) for a,rs in result.items()}


def infer_jump(a,recurrences):
    result=set(jump_index(len(a)).get(tuple(a),()))
    for r in recurrences:
        if r.family=='linear_Q':
            j=jump_from_gf(r)
            if j and certify_equivalence(r,j): result.add(j)
    return sorted(result,key=lambda r:(r.cost(),r.text()))


def infer(a,stage='6C',max_order=8,max_degree=2,extra=2):
    if not a or any(type(x)!=int for x in a): raise ValueError('integer prefix required')
    b=infer_recurrences(a,max_order,max_degree,extra)
    c=infer_jump(a,b) if stage=='6C' else []
    return b,c

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('sequence',nargs='+',type=int); p.add_argument('--stage',choices=['6B','6C'],default='6C'); p.add_argument('--horizon',type=int,default=10); p.add_argument('--max-degree',type=int,default=2); args=p.parse_args()
    b,c=infer(args.sequence,args.stage,max_degree=args.max_degree)
    print('Finite Hankel rank:',hankel_rank(args.sequence))
    for r in (b+c)[:15]:
        print(r.text())
        try: print('next:',r.terms(len(args.sequence)+args.horizon)[len(args.sequence):])
        except ArithmeticError as e: print('abstain:',e)
        if isinstance(r,Jump): print('equivalent to linear candidate:',any(certify_equivalence(x,r) for x in b))
        elif r.family=='linear_Q': print('minimal known-model linear dimension:',r.minimal_linear_dimension(), 'GF (ascending coefficients):',r.rational_gf())
