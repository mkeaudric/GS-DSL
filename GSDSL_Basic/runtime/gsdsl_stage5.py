"""Bounded inverse GS-DSL synthesis, Python 3.10+, standard library only.
Search a fixed parameterized grammar, not arbitrary programs. All counts exact.
Text is a canonical display for this prototype, not a general parser input.
"""
from dataclasses import dataclass
from collections import Counter
from itertools import product
from math import comb, factorial
from fractions import Fraction
import argparse, json

@dataclass(frozen=True)
class Rule:
    family: str
    p: tuple
    def text(self):
        p=self.p; f=self.family
        if f=='level':
            a,b=p; return f'start 1\nbranch {a}*level+{b}\ncount all'
        if f=='matrix':
            d,flat,mu,w=p
            lines=[f'start {v} as {i}' for i,v in enumerate(mu) if v]
            for i in range(d):
                for j in range(d):
                    if flat[i*d+j]: lines.append(f'at {i}: emit {j} * {flat[i*d+j]}')
            lines.append('observe '+','.join(map(str,w)))
            return '\n'.join(lines)
        if f=='walk':
            h,a,b,u,d,obs=p
            return f'start 1 as {h}\nat k: emit k * ({a}*k+{b}); emit k+1 * {u}; if k>0 emit k-1 * {d}\ncount {obs}'
        if f=='interval':
            root,lo,delta=p; return f'start 1 as {root}\nat k: for j in {lo}..k+{delta}: emit j\ncount all'
        if f=='pair':
            delta,lo=p; return f'start 1 as EMPTY\nat EMPTY: emit (INF,{lo})\nat (p,q): emit (q,{lo}); if q+{delta}<=p emit (p,q+{delta})\ncount all'
        if f=='cycle':
            weights,=p; return f'start 1 as 0\nat k: emit (k+1) mod {len(weights)}\nobserve {weights}'
        if f=='newton':
            coeff,=p; return f'start 1 as 0\nat k: emit k; if k<{len(coeff)-1} emit k+1\nobserve {coeff}'
        if f=='binomial':
            c,base=p; return f'transform add_self {c} (internal clock)\n'+base.text()
        if f=='macro':
            m,base=p; return f'transform advance {m}\n'+base.text()
        raise ValueError(f)
    def cost(self): return len(self.text().encode('utf-8'))
    def terms(self,n):
        p=self.p; f=self.family
        if f=='level':
            a,b=p; v=1; out=[]
            for k in range(n): out.append(v); v*=a*k+b
            return out
        if f=='matrix':
            d,flat,mu,w=p; v=mu; out=[]
            for _ in range(n):
                out.append(sum(i*j for i,j in zip(v,w)))
                v=tuple(sum(v[i]*flat[i*d+j] for i in range(d)) for j in range(d))
            return out
        if f=='cycle':
            weights,=p; return [weights[i%len(weights)] for i in range(n)]
        if f=='newton':
            coeff,=p; return [sum(c*comb(i,k) for k,c in enumerate(coeff) if k<=i) for i in range(n)]
        if f=='binomial':
            c,base=p; a=base.terms(n); return [sum(comb(i,k)*c**(i-k)*a[k] for k in range(i+1)) for i in range(n)]
        if f=='macro':
            m,base=p; return base.terms(m*(n-1)+1)[::m] if n else []
        pop=Counter({p[0] if f in ('walk','interval') else None:1}); out=[]
        for _ in range(n):
            out.append(pop[0] if f=='walk' and p[-1]=='zero' else sum(pop.values()))
            nxt=Counter()
            for k,v in pop.items():
                if f=='walk':
                    _,a,b,u,d,_=p
                    if a*k+b: nxt[k]+=v*(a*k+b)
                    if u: nxt[k+1]+=v*u
                    if k and d: nxt[k-1]+=v*d
                elif f=='interval':
                    _,lo,delta=p
                    for j in range(lo,k+delta+1): nxt[j]+=v
                elif f=='pair':
                    delta,lo=p
                    if k is None: nxt[(None,lo)]+=v
                    else:
                        prev,last=k; nxt[(last,lo)]+=v
                        if prev is None or last+delta<=prev: nxt[(prev,last+delta)]+=v
                else: raise ValueError(f)
            pop=nxt
        return out

def grammar(prefix,min_period_repeats=1):
    """Finite grammar; parameters explicit in ranges, not named sequence lookup."""
    for a,b in product(range(4),range(5)): yield Rule('level',(a,b))
    for flat in product(range(4),repeat=4):
        for w in ((1,0),(0,1),(1,1)):
            yield Rule('matrix',(2,flat,(1,0),w))
    for h,a,b,u,d,obs in product(range(3),range(3),range(3),range(3),range(3),('all','zero')):
        yield Rule('walk',(h,a,b,u,d,obs))
    for root,lo,delta in product(range(4),range(4),range(3)):
        yield Rule('interval',(root,lo,delta))
    for delta,lo in product(range(1,3),range(1,3)): yield Rule('pair',(delta,lo))
    # Data-inferred parameters for a bounded period and finite-difference grammar.
    for period in range(1,min(6,len(prefix)//min_period_repeats)+1):
        yield Rule('cycle',(tuple(prefix[:period]),))
    row=list(prefix); coeff=[]
    for degree in range(min(5,len(prefix))):
        coeff.append(row[0]); row=[b-a for a,b in zip(row,row[1:])]
        if min(coeff)>=0: yield Rule('newton',(tuple(coeff),))

def solve_square(A,b):
    """Exact rational Gaussian elimination; return None if singular."""
    n=len(b); aug=[[Fraction(v) for v in row]+[Fraction(t)] for row,t in zip(A,b)]
    for k in range(n):
        pivot=next((i for i in range(k,n) if aug[i][k]),None)
        if pivot is None: return None
        aug[k],aug[pivot]=aug[pivot],aug[k]
        v=aug[k][k]; aug[k]=[x/v for x in aug[k]]
        for i in range(n):
            if i!=k:
                v=aug[i][k]; aug[i]=[x-v*y for x,y in zip(aug[i],aug[k])]
    return tuple(row[-1] for row in aug)

def guess_recurrence(prefix,max_order=6):
    """Candidate minimal homogeneous recurrence, not proof absent a dimension bound."""
    for r in range(1,min(max_order,len(prefix)//2)+1):
        c=solve_square([prefix[i:i+r] for i in range(r)],prefix[r:2*r])
        if c is not None and all(sum(c[j]*prefix[i+j] for j in range(r))==prefix[i+r] for i in range(len(prefix)-r)):
            return c
    return None

def recurrence_model(prefix):
    c=guess_recurrence(prefix)
    if c is None or any(v<0 or v.denominator!=1 for v in c): return None
    r=len(c); P=[[0]*r for _ in range(r)]
    for j in range(r-1): P[j+1][j]=1
    for j in range(r): P[j][-1]=int(c[j])
    return Rule('matrix',(r,tuple(x for row in P for x in row),tuple(prefix[:r]),(1,)+(0,)*(r-1)))

def direct(prefix,min_period_repeats=1):
    matches={r for r in grammar(prefix,min_period_repeats) if r.terms(len(prefix))==list(prefix)}
    r=recurrence_model(prefix)
    if r is not None:
        assert r.terms(len(prefix))==list(prefix)
        matches.add(r)
    return sorted(matches,key=lambda r:(r.cost(),r.text(),r.family))

def inverse_binomial(prefix,c):
    return [sum(comb(n,k)*(-c)**(n-k)*prefix[k] for k in range(n+1)) for n in range(len(prefix))]

def synthesize(prefix, transforms=True, min_period_repeats=1):
    if not prefix or any(type(v)!=int or v<0 for v in prefix): raise ValueError('nonempty nonnegative integer prefix required')
    if min_period_repeats<1: raise ValueError("min_period_repeats must be positive")
    matches=direct(prefix,min_period_repeats)
    if transforms:
        for c in (1,2):
            base=inverse_binomial(prefix,c)
            if min(base)<0: continue
            for r in direct(base,min_period_repeats):
                q=Rule('binomial',(c,r))
                assert q.terms(len(prefix))==list(prefix)
                matches.append(q)
        # Forward search for macro steps. Inverting a subsequence is not unique.
        for h,a,b,u,d,obs in product(range(2),range(2),range(2),range(2),range(2),('all','zero')):
            base=Rule('walk',(h,a,b,u,d,obs))
            for m in (2,3):
                r=Rule('macro',(m,base))
                if r.terms(len(prefix))==list(prefix): matches.append(r)
    return sorted(set(matches),key=lambda r:(r.cost(),r.text(),r.family))

def independent_targets(n):
    fib=[1,1]
    for i in range(2,n): fib.append(fib[-1]+fib[-2])
    bell=[1]
    for i in range(1,n): bell.append(sum(comb(i-1,k)*bell[k] for k in range(i)))
    cat=[comb(2*i,i)//(i+1) for i in range(n)]
    mot=[sum(comb(i,2*k)*cat[k] for k in range(i//2+1)) for i in range(n)]
    part=[1]+[0]*(n-1)
    for k in range(1,n):
        for i in range(k,n): part[i]+=part[i-k]
    tri=[1,1,2]
    for i in range(3,n): tri.append(sum(tri[-3:]))
    return {'powers2':[2**i for i in range(n)],'factorial':[factorial(i) for i in range(n)],'double_factorial_even':[2**i*factorial(i) for i in range(n)],'fibonacci':fib[:n],'catalan':cat,'bell':bell,'motzkin':mot,'partition':part,'square':[i*i for i in range(n)],'central_binomial':[comb(2*i,i) for i in range(n)],'period4':[ (2,1,0,1)[i%4] for i in range(n)],'partial_permutations':[sum(comb(i,k)*factorial(k) for k in range(i+1)) for i in range(n)],'binomial_partition':[sum(comb(i,k)*part[k] for k in range(i+1)) for i in range(n)],'tribonacci':tri[:n],'self_power':[i**i for i in range(n)]}

def benchmark(train=8,test=12,min_period_repeats=1):
    results=[]
    for name,values in independent_targets(train+test).items():
        candidates=synthesize(values[:train],min_period_repeats=min_period_repeats); best=candidates[0] if candidates else None
        good=sum(r.terms(train+test)==values for r in candidates)
        results.append(dict(name=name,train=train,test=test,min_period_repeats=min_period_repeats,candidates=len(candidates),holdout_matches=good,top1_pass=bool(best and best.terms(train+test)==values),family=best.family if best else None,cost=best.cost() if best else None,dsl=best.text() if best else None,first_prediction=best.terms(train+1)[-1] if best else None,expected=values[train]))
    return results

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('sequence',nargs='*',type=int); p.add_argument('--benchmark',action='store_true'); p.add_argument('--train',type=int,default=8); p.add_argument('--test',type=int,default=12); p.add_argument('--top',type=int,default=5); p.add_argument('--min-period-repeats',type=int,default=1); args=p.parse_args()
    if args.benchmark:
        if args.train<3 or args.test<1: p.error('benchmark requires train >=3, test >=1')
        print(json.dumps(benchmark(args.train,args.test,args.min_period_repeats),indent=2))
    elif args.sequence:
        matches=synthesize(args.sequence,min_period_repeats=args.min_period_repeats); print(f'{len(matches)} prefix-compatible candidates (not proofs)')
        for r in matches[:args.top]: print(f'\n{r.family}, cost={r.cost()}\n{r.text()}\nnext: {r.terms(len(args.sequence)+5)[len(args.sequence):]}')
    else: p.print_help()
