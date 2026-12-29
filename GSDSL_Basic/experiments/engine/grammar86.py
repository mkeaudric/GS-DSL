"""Bounded compositional feature enumeration and exact sparse affine synthesis.
No OEIS identity or future targets enter this module.
"""
from collections import defaultdict
from functools import lru_cache
from fractions import Fraction
from math import gcd,lcm
from gsdsl_stage7c import E,V,N,add,mul,evaluate
from gsdsl_stage7e import norm,expr_cost
from gsdsl_stage7d import DOMAIN
from gsdsl_stage7b import arith
from latent84 import signature

def key(e):return expr_cost(e),repr(e)
def ordered(es):return tuple(sorted(set(map(norm,es)),key=key))
def A(op,x,b=0):return E('arith',op,x,b)
def shift(x,j):return norm(add(x,j))
def unary(es,extended=False):
    for x in es:
        for f in ('sqrt','square','popcount','oddpart','prime','tau','sigma','phi','mobius','primepi','nthprime'):
            yield A(f,x)
        for b in (2,3,4,5,7,10):
            for f in ('mod','floor','digitsum','v'):
                yield A(f,x,b)
        if extended:
            for b in (2,3,10):
                for f in ('reverse','digitlen','firstdigit'):
                    yield A(f,x,b)

@lru_cache(None)
def clock_grammar():
    # Affine index, triangular row/column, block quotient/residue and nested arithmetic.
    seeds=[shift(N,j) for j in range(6)]
    bases=seeds+[add(mul(q,N),j) for q in (2,3,4) for j in range(q)]
    for j in range(3):
        n=shift(N,j)
        r=E('floor',add(A('sqrt',add(mul(8,n),1)),-1),2)
        c=add(n,mul(-1,E('exact',mul(r,add(r,1)),2)))
        bases+= [r,c,add(r,1),add(c,1),add(r,mul(-1,c)),add(r,c)]
    vals=bases+list(unary(bases,True))
    # Structured depth-two unary composition on index-derived features.
    inner=[A(f,shift(N,j),b) for j in (0,1,2) for f,b in
        [('nthprime',0),('sqrt',0),('square',0),('phi',0),('tau',0),('sigma',0),
         ('popcount',0),('digitsum',10),('floor',2),('floor',3),('floor',10)]]
    for x in inner:
        vals += [x,shift(x,1),shift(x,-1)]
        for z in (x,shift(x,1),shift(x,-1)):
            vals += [A(f,z) for f in ('sqrt','square','popcount','tau','phi','sigma','prime','oddpart')]
            vals += [A(f,z,b) for f,b in [('mod',2),('mod',10),('digitsum',10),('v',2)]]
    vals += [E('pow',b,shift(N,j)) for b in (2,3,4,5,10) for j in (0,1)]
    # Binary compositions between triangular coordinates, affine index,
    # quotient/residue and simple arithmetic outputs.
    for x in bases[18:]:
        for y in (shift(N,1),shift(x,1),A('floor',N,2),A('mod',N,2)):
            vals.extend((mul(x,y),E('gcd',x,y),E('mod',x,y),E('floor',x,y)))
    return ordered(vals)

@lru_cache(None)
def register_grammar(r):
    xs=[V(i) for i in range(r)];z=xs+[N]
    vals=z+[shift(N,j) for j in (1,2,3)]+[mul(x,x) for x in xs]
    for i,x in enumerate(z):
        for y in z[i+1:]:
            vals.extend((add(x,y),add(x,mul(-1,y)),mul(x,y),E('gcd',x,y)))
    for x in xs:
        for y in xs:
            if x!=y:vals.extend((E('mod',x,y),E('floor',x,y)))
        vals += [E('gcd',x,shift(N,j)) for j in (1,2,3)]
        vals += [A(f,x,b) for f,b in [('sqrt',0),('square',0),('popcount',0),('digitsum',10),('reverse',10),('oddpart',0),('v',2),('tau',0),('phi',0)]]
        for q in (2,3,4,5,7,10):vals.extend((E('mod',x,q),E('floor',x,q)))
    # Two-level expressions combining features with the current index or another lag.
    for i,x in enumerate(xs):
        for y in xs[i+1:]:
            for q in (2,3,5,7):
                vals.extend((E('mod',add(x,y),q),E('mod',mul(x,y),q),E('gcd',add(x,q),y)))
    return ordered(vals)

def vector_bank(es,rows,alias=2):
    # Recursive vector interpretation; expensive primitives use stricter search limits
    # than the unchanged interpreter. Never approximate a vector.
    cache={}
    def get(e):
        if e in cache:return cache[e]
        try:
            if type(e)==int:v=(e,)*len(rows)
            elif e==N:v=tuple(n for x,n in rows)
            elif e[0]=='reg':v=tuple(x[e[1]] for x,n in rows)
            elif e[0]=='arith':
                op,z,b=e[1:];u=get(z)
                if u is None:return None
                lim=128 if op=='nthprime' else 500 if op in ('primepi','tau','sigma','phi','mobius') else 10000 if op=='prime' else None
                if lim is not None and any(abs(x)>lim for x in u):return None
                v=tuple(arith(op,x,b) for x in u)
            else:
                parts=[get(t) for t in e[1:]]
                if any(t is None for t in parts):return None
                # Evaluate operator on already evaluated literals.
                v=tuple(evaluate(E(e[0],*vs),(),0) for vs in zip(*parts))
            if any(t.bit_length()>2048 for t in v):v=None
        except DOMAIN:v=None
        cache[e]=v;return v
    groups=defaultdict(list)
    for e in es:
        v=get(e)
        if v is not None and len(groups[v])<alias:groups[v].append(e)
    out=[(v,e) for v,ee in groups.items() for e in ee if len(set(v))>1]
    return tuple(out),len(cache)

@lru_cache(maxsize=8)
def clock_bank(m):
    return vector_bank(clock_grammar(),[((),i) for i in range(m)])

def fit(bank,target,stats,pairs=True,cap=10,anchors=False):
    target=tuple(target);out=set()
    if len(target)<5:return []
    if len(set(target))==1:return [target[0]] if abs(target[0])<=10000 else []
    table=defaultdict(list)
    for v,e in bank:
        s,g=signature(v)
        if s is not None:table[s].append((v,e,g))
    def attempt(res,first=None):
        s,g=signature(res)
        if s is None:
            if first is not None and abs(res[0])<=10000:out.add(norm(add(first,res[0])))
            return
        for v,e,h in table.get(s,()):
            p=Fraction(g,h);b=Fraction(res[0])-p*v[0];q=lcm(p.denominator,b.denominator)
            u,c=int(p*q),int(b*q)
            if q>16 or abs(u)>128 or abs(c)>10000:continue
            # Exact matching in all observed rows, and no free parameter interpolation.
            stats['constraints_matched']+=1
            term=norm(E('exact',add(mul(u,e),c),q))
            out.add(norm(add(first,term)) if first is not None else term)
    attempt(target)
    if pairs:
        for v,e in bank:
            for k in (-2,-1,1,2):
                stats['residual_queries']+=1
                attempt(tuple(t-k*u for t,u in zip(target,v)),norm(mul(k,e)))
    if anchors and not out:
        # Anchored three-feature search: one lag coordinate +/-1, plus
        # a second feature +/-1 or 2 and a rational affine third feature.
        # Search only when cheaper one/two-feature grammar has no fit.
        for av,ae in bank:
            if not (isinstance(ae,tuple) and ae[0]=='reg'):continue
            for sign in (-1,1):
                r=tuple(t-sign*u for t,u in zip(target,av));anchor=norm(mul(sign,ae))
                for v,e in bank:
                    if e==ae:continue
                    for k in (-2,-1,1,2):
                        stats['anchored_queries']+=1
                        attempt(tuple(t-k*u for t,u in zip(r,v)),norm(add(anchor,mul(k,e))))
    return sorted(out,key=key)[:cap]
