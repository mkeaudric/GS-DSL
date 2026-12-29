"""Bounded structural induction, no new DSL operations or OEIS lookup."""
from collections import Counter
from functools import lru_cache
from dataclasses import replace
from itertools import combinations_with_replacement
from math import gcd
from fractions import Fraction
from gsdsl_stage7c import Graph,Edge,View,V,N,E,add,mul,evaluate
from gsdsl_stage7d import DOMAIN
from grammar86 import A,ordered,vector_bank,fit
from arithmetic87 import factor,local_grammar,apply,factor_graph
from filter87 import eq,le,neg,all_of
from gsdsl_stage7e import norm,expr_cost

# Coordinates are updated by the existing integer-register graph. Row-major
# simplex of dimension 2 or 3, and rectangular rows, with fixed origin.
def lattice(kind,offset=0,width=0,expr=1):
    r,c,k=map(V,range(3))
    if kind=='rect':
        init=(offset,0); edges=(Edge('A','A',(r,add(c,1)),guard=neg(eq(c,width-1))),Edge('A','A',(add(r,1),0),guard=eq(c,width-1)))
    elif kind=='tri':
        init=(offset,0); edges=(Edge('A','A',(r,add(c,1)),guard=neg(eq(c,r))),Edge('A','A',(add(r,1),0),guard=eq(c,r)))
    elif kind=='tetra':
        init=(offset,0,0); last=eq(add(c,k),r); end=eq(c,r)
        edges=(Edge('A','A',(r,c,add(k,1)),guard=neg(last)),Edge('A','A',(r,add(c,1),0),guard=all_of(last,neg(end))),Edge('A','A',(add(r,1),0,0),guard=all_of(last,end)))
    else:raise ValueError(kind)
    return Graph((('A',init,1),),edges,(('A',expr),))

def coords(kind,offset,width,m):
    r,c,k=offset,0,0; out=[]
    for _ in range(m):
        out.append(((r,c,k) if kind=='tetra' else (r,c),0))
        if kind=='tetra':
            if c+k<r:k+=1
            elif c<r:c+=1;k=0
            else:r+=1;c=k=0
        elif c<(width-1 if kind=='rect' else r):c+=1
        else:r+=1;c=0
    return out

@lru_cache(None)
def features(dim):
    r,c,k=map(V,range(3));v=[r,c] if dim==2 else [r,c,k]
    rest=add(r,*[mul(-1,x) for x in v[1:]])
    b=v+[rest,add(*v)]
    e=list(b)+[mul(x,y) for x,y in combinations_with_replacement(b,2)]
    e += [mul(x,y,z) for x,y,z in combinations_with_replacement(v,3)]
    for x in b:
        e += [A(op,add(x,j)) for op in ('phi','tau','sigma','popcount','prime','sqrt') for j in (0,1)]
        e += [E('mod',x,q) for q in (2,3,4,5)]
    e += [E('gcd',add(x,j),add(y,j)) for x,y in combinations_with_replacement(v,2) if x!=y for j in (0,1)]
    return ordered(e)

@lru_cache(maxsize=64)
def bank(kind,off,width,m):return vector_bank(features(3 if kind=='tetra' else 2),coords(kind,off,width,m),alias=2)[0]

def fit_two(bank,target,stats,cap=6):
    """Two arbitrary rational coefficients + intercept, exact pivot equations.
    Distinct vectors only during search; preserve bounded expression aliases.
    Reject by cross-multiplication on all rows, never floating point.
    """
    t=tuple(target);dy=tuple(x-t[0] for x in t);seen=set();xs=[];out=set()
    for v,e in bank:
        if v in seen:continue
        seen.add(v);d=tuple(x-v[0] for x in v)
        pivot=next((i for i,x in enumerate(d) if x),None)
        if pivot is not None:xs.append((v,e,d,pivot))
    for j,(v,e,d,i) in enumerate(xs):
        for w,f,z,_ in xs[j+1:]:
            # Select independent equation; determinant nonzero.
            k=next((k for k in range(1,len(t)) if d[i]*z[k]!=d[k]*z[i]),None)
            if k is None:continue
            det=d[i]*z[k]-d[k]*z[i];p=dy[i]*z[k]-dy[k]*z[i];q=d[i]*dy[k]-d[k]*dy[i]
            stats['lattice_pair_queries']+=1
            if not p or not q:continue
            if any(p*a+q*b!=det*y for a,b,y in zip(d,z,dy)):continue
            c=det*t[0]-p*v[0]-q*w[0];g=gcd(gcd(gcd(abs(p),abs(q)),abs(c)),abs(det));p,q,c,det=(x//g for x in (p,q,c,det))
            if det<0:p,q,c,det=-p,-q,-c,-det
            if det>16 or max(abs(p),abs(q))>128 or abs(c)>10000:continue
            out.add(norm(E('exact',add(mul(p,e),mul(q,f),c),det)))
    return sorted(out,key=lambda e:(expr_cost(e),repr(e)))[:cap]

def infer_lattice(a,stats,cap=10):
    if len(a)<15 or len(set(a))<4 or max(x.bit_length() for x in a)>128:return []
    opts=[('tri',i,0) for i in (0,1,2)]+[('rect',i,w) for w in range(2,7) for i in (0,1)]+[('tetra',i,0) for i in (0,1)]
    out=[]
    for kind,off,w in opts:
        b=bank(kind,off,w,len(a));stats['lattice_shapes']+=1
        es=fit(b,a,stats,cap=4)
        if not es:es=fit_two(b,a,stats,cap=4)
        for expr in es:
            g=lattice(kind,off,w,expr)
            if tuple(g.terms(len(a)))==tuple(a):out.append((g,kind));stats['lattice_fits']+=1
    return sorted(out,key=lambda z:expr_cost(z[0].observations[0][1]))[:cap]

# Additive arithmetic functions: f(n)=offset + sum over prime powers F(p,e,p^e).
# Reuse exactly the factor machine, changing the accumulator monoid only.
def additive_value(n,e,b=0):return b+sum(evaluate(e,t,0) for t in factor(n))
def additive_graph(start,e,b=0,stride=80):
    g=factor_graph(start,e,1,stride).graph
    # Factor graph transition update: accumulator initialized to 1, each
    # completed prime power multiplies by local factor. Replace only these slots.
    edges=[]
    for edge in g.edges:
        r=list(edge.registers)
        if edge.source=='H' and edge.target=='F':r[-1]=0
        elif edge.source=='F':
            idx=1 if edge.target=='H' else 5
            ex=r[idx]
            if isinstance(ex,tuple) and ex[0]=='mul' and ex[1]==V(5):r[idx]=add(*ex[1:])
        edges.append(replace(edge,registers=tuple(r)))
    return View(Graph((('H',(start,additive_value(start,e)),1),),tuple(edges),(('H',add(V(1),b)),('F',0))),stride=stride)

def infer_additive(a,stats,cap=6):
    if len(a)<15 or max(x.bit_length() for x in a)>128:return []
    out=[]
    for off in (1,2,3,4):
        fs=[factor(n) for n in range(off,off+len(a))];base=a[0] if off==1 else 0
        idx=[i for i,t in enumerate(fs) if len(t)==1]
        if len(idx)<7:continue
        if any(a[i]!=a[t[0][2]-off]+a[(off+i)//t[0][2]-off]-base for i,t in enumerate(fs) if len(t)>1 and t[0][2]>=off and (off+i)//t[0][2]>=off):continue
        b,_=vector_bank(local_grammar(),[(fs[i][0],0) for i in idx]);stats['additive_offsets']+=1
        for e in ordered(tuple(fit(b,[a[i]-base for i in idx],stats,cap=12))+local_grammar()):
            try:
                if all(additive_value(off+i,e,base)==x for i,x in enumerate(a)):
                    out.append((additive_graph(off,e,base),'additive'));stats['additive_fits']+=1
                    if len(out)>=cap:return out
            except DOMAIN:pass
    return out
