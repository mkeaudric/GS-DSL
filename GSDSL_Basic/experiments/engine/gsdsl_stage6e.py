"""Stage 6E: exact linear-transform algebra, bounded class search, coding cost.
All transforms act on integer OGF coefficients; Euler and square are opaque barriers.
No holdout values are read by synthesis. Optimality is relative to the finite
transform dictionary, depth, inherited base enumerator and chosen code.
"""
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from math import gcd, lcm
from collections import Counter
import argparse, json
from gsdsl_stage6d import TRANSFORMS, Composite, inverse, forward, baseline, base_candidates


def trim(p):
    p=list(p)
    while p and not p[-1]:p.pop()
    return tuple(p)

def add(a,b):return trim(tuple((a[i] if i<len(a) else 0)+(b[i] if i<len(b) else 0) for i in range(max(len(a),len(b)))))
def scale(a,c):return trim(tuple(c*x for x in a))
def mul(a,b):
    if not a or not b:return ()
    c=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return trim(c)
def divmodp(a,b):
    a=list(map(Q,a));b=tuple(map(Q,b));q=[Q(0)]*max(0,len(a)-len(b)+1)
    if not b:raise ZeroDivisionError
    while a and len(a)>=len(b):
        i=len(a)-len(b);c=a[-1]/b[-1];q[i]=c
        for j,x in enumerate(b):a[i+j]-=c*x
        while a and not a[-1]:a.pop()
    return trim(q),tuple(a)
def pgcd(a,b):
    while b:a,b=b,divmodp(a,b)[1]
    return scale(a,1/Q(a[-1])) if a else ()

@lru_cache(maxsize=65536)
def rat(p,q):
    p,q=trim(p),trim(q)
    if not q:raise ZeroDivisionError
    if not p:return ((),(1,))
    g=pgcd(p,q);p,r=divmodp(p,g);q,s=divmodp(q,g)
    assert not r and not s
    d=lcm(*(x.denominator for x in p+q));p=tuple(int(x*d) for x in p);q=tuple(int(x*d) for x in q)
    k=gcd(*(p+q));k=k if q[-1]>0 else -k
    return tuple(x//k for x in p),tuple(x//k for x in q)

def rmul(a,b):return rat(mul(a[0],b[0]),mul(a[1],b[1]))
def rdiv(a,b):return rat(mul(a[0],b[1]),mul(a[1],b[0]))
def radd(a,b):return rat(add(mul(a[0],b[1]),mul(b[0],a[1])),mul(a[1],b[1]))
def rpow(a,n):
    b=ONE
    for _ in range(n):b=rmul(b,a)
    return b
ONE=((1,),(1,)); Z=((0,1),(1,)); ID=(ONE,Z)

@lru_cache(maxsize=65536)
def extend(key,t):
    # path is outermost first. A block acts as g(z)*A(f(z)).
    # Appending t on the inside means substituting f into elementary operator.
    if t in ('euler','square'):return key+(t,ID)
    g,f=key[-1]
    if t in ('sum','difference') or t.startswith('binomial:'):
        c=int(t.split(':')[1]) if t.startswith('binomial:') else 1
        den=rat(add(f[1],scale(f[0],-c)),f[1])
        if t=='difference':g=rmul(g,den)
        else:g=rdiv(g,den)
        if t.startswith('binomial:'):f=rdiv(f,den)
    elif t.startswith('jump:'):f=radd(f,rpow(f,int(t.split(':')[1])))
    else:raise ValueError(t)
    return key[:-1]+((g,f),)

def canonical(path):
    key=(ID,)
    for t in path:key=extend(key,t)
    return key

@dataclass(frozen=True)
class Catalog:
    paths:tuple
    per_depth:tuple
    raw_paths:int

@lru_cache(maxsize=8)
def catalog(depth,quotient=True):
    if not 0<=depth<=4:raise ValueError('depth must be 0..4')
    layer={(ID,):()}; best=dict(layer);counts=[1]
    if not quotient:
        from itertools import product
        paths=tuple(p for d in range(1,depth+1) for p in product(TRANSFORMS,repeat=d))
        return Catalog(paths,tuple(len(TRANSFORMS)**d for d in range(depth+1)),len(paths))
    for d in range(1,depth+1):
        nxt={}
        for k,p in layer.items():
            for t in TRANSFORMS:
                c=extend(k,t);q=p+(t,)
                if c not in nxt or q<nxt[c]:nxt[c]=q
        for k,p in nxt.items():
            if k not in best or (len(p),p)<(len(best[k]),best[k]):best[k]=p
        layer=nxt;counts.append(len(nxt))
    paths=tuple(sorted((p for p in best.values() if p),key=lambda p:(len(p),p)))
    return Catalog(paths,tuple(counts),sum(len(TRANSFORMS)**d for d in range(1,depth+1)))

def gamma_bits(n):
    if n<1:raise ValueError('positive gamma code required')
    return 2*n.bit_length()-1

def split(rule):
    path=()
    while isinstance(rule,Composite):path+=rule.path;rule=rule.base
    return path,rule

def base_bits(rule):
    # self-delimiting length+UTF8; no claim of a universal optimal MDL code.
    n=len(rule.text().encode('utf-8'));return gamma_bits(n+1)+8*n

def code_bits(rule):
    path,base=split(rule)
    # unary depth d+1 bits and fixed 4-bit transform symbols; base length gamma.
    return 1+5*len(path)+base_bits(base)

def rank_key(rp):return (code_bits(rp[0]),rp[0].text())

def search(a,h=10,depth=2,max_nodes=None,quotient=True,incumbents=(),best_only=False):
    a=tuple(a);m=len(a)
    if not a or any(type(x)!=int for x in a) or h<1:raise ValueError('integer prefix and positive horizon required')
    cat=catalog(depth,quotient);out=list(incumbents);bound=min((code_bits(r) for r,_ in out),default=float('inf'))
    stats=Counter();stats['raw_paths']=cat.raw_paths;stats['classes']=len(cat.paths);stats['identity_or_equivalent_removed']=cat.raw_paths-len(cat.paths)
    # Cache exact inverse prefixes and base results, NOT semantic equivalence of paths.
    latent={():a};bases={};truncated=False
    def get(p):
        if p not in latent:
            prev=get(p[:-1]);stats['inverse_calls']+=1
            if prev is None:latent[p]=None
            else:
                try:
                    b=inverse(prev,p[-1]);assert forward(b,p[-1])==prev;latent[p]=b
                except (ArithmeticError,ValueError,OverflowError):latent[p]=None
        return latent[p]
    bases[a]=base_candidates(a,True);stats['root_base_calls']=1
    for base in bases[a]:
        try:
            if tuple(base.terms(m))!=a:continue
            pred=base.terms(m+h)[m:]
            if len(pred)!=h or not all(type(x)==int for x in pred):continue
        except (ArithmeticError,ValueError,OverflowError):continue
        out.append((base,pred));bound=min(bound,code_bits(base))
    for i,path in enumerate(cat.paths):
        # Every nonempty base text costs >= 8+3 bits; even empty costs 1 bit.
        # Strict > preserves all minimum-cost ties. In best_only mode this
        # bound certifies ranking only, not oracle/coverage of all candidates.
        if best_only and 1+5*len(path)+1>bound:
            stats['bound_pruned']+=1;continue
        if max_nodes is not None and stats['nodes']>=max_nodes:truncated=True;break
        stats['paths_checked']+=1
        b=get(path)
        if b is None:stats['domain_rejected']+=1;continue
        # No prefix-equality pruning: equality modulo z^m is not operator equality.
        stats['nodes']+=1
        if b not in bases:
            bases[b]=base_candidates(b,True);stats['base_calls']+=1
        else:stats['base_cache_hits']+=1
        for base in bases[b]:
            r=Composite(path,base)
            if best_only and code_bits(r)>bound:stats['candidate_bound_pruned']+=1;continue
            try:
                if tuple(r.terms(m))!=a:continue
                pred=r.terms(m+h)[m:]
                if len(pred)!=h or not all(type(x)==int for x in pred):continue
            except (ArithmeticError,ValueError,OverflowError):continue
            out.append((r,pred));bound=min(bound,code_bits(r))
    out.sort(key=rank_key)
    unique={}
    for rp in out:unique.setdefault((rp[0].text(),tuple(rp[1])),rp)
    out=list(unique.values())
    if best_only and out:out=[rp for rp in out if code_bits(rp[0])==bound]
    stats=dict(stats);stats['truncated']=truncated;stats['relative_minimum_certified']=not truncated and bool(out);stats['best_only']=best_only
    return out,stats

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--depth',type=int,default=2);p.add_argument('--horizon',type=int,default=10);p.add_argument('--max-nodes',type=int);p.add_argument('--best-only',action='store_true');args=p.parse_args()
    old=baseline(args.sequence,args.horizon);r,stats=search(args.sequence,args.horizon,args.depth,args.max_nodes,incumbents=old,best_only=args.best_only)
    print(json.dumps(stats,indent=2))
    for rule,pred in r[:5]:print(code_bits(rule),'bits\n'+rule.text()+'\nnext:',pred)
