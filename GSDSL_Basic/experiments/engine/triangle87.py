"""Induce row-major triangular arrays using exact within-row ratios.
Graph tracks (row,column,value); ratio learned from observed adjacent cells.
No binomial or triangle opcode is added.
"""
from collections import defaultdict
from fractions import Fraction
from math import gcd
from gsdsl_stage7c import Graph,Edge,V,E,add,mul,evaluate
from gsdsl_stage7d import DOMAIN
from gsdsl_stage7e import norm,expr_cost
from grammar86 import ordered,vector_bank,fit
from filter87 import eq,neg

def proportional(v):
    g=0
    for x in v:g=gcd(g,x)
    if not g:return None,0
    if next(x for x in v if x)<0:g=-g
    return tuple(x//g for x in v),g

def infer(a,stats,cap=8):
    if len(a)<12 or any(x.bit_length()>256 for x in a):return []
    r,c,x=V(0),V(1),V(2);row=0;col=0;positions=[]
    for z in a:
        positions.append((row,col,z))
        if col==row:row+=1;col=0
        else:col+=1
    starts=[(r,z) for r,c,z in positions if c==0]
    if len(starts)<4:return []
    rows=[(p,0) for p in positions[:-1] if p[1]<p[0]]
    targ=tuple(a[i+1] for i,p in enumerate(positions[:-1]) if p[1]<p[0]);xs=tuple(p[0][2] for p in rows)
    if len(rows)<7 or sum(x!=0 for x in xs)<6:return []
    base=[1]+[add(t,j) for t in (r,c,add(r,mul(-1,c)),add(r,c)) for j in (-1,0,1,2,3)]
    es=ordered(tuple(base)+tuple(mul(u,v) for i,u in enumerate(base) for v in base[i:]))
    fs=[]
    for e in es:
        try:v=tuple(evaluate(e,p,0) for p,_ in rows)
        except DOMAIN:continue
        fs.append((v,e))
    table=defaultdict(list)
    for v,e in fs:
        sig,k=proportional(tuple(t*u for t,u in zip(xs,v)))
        if sig is not None and len(table[sig])<3:table[sig].append((e,k))
    ratios=[]
    for v,e in fs:
        if not all(v):continue
        sig,k=proportional(tuple(t*u for t,u in zip(targ,v)))
        if sig is None:continue
        for f,h in table.get(sig,()):
            q=Fraction(k,h)
            if abs(q.numerator)>16 or q.denominator>16:continue
            ex=norm(E('exact',mul(x,q.numerator,f),mul(q.denominator,e)))
            ratios.append(ex);stats['triangle_ratio_fits']+=1
    # Learn first cell as function of new row. At least 4 starts; restrict to
    # constant, affine row or fixed small powers, not high-degree interpolation.
    srows=[((r0,),0) for r0,z in starts];st=tuple(z for r0,z in starts)
    sb=[V(0),add(V(0),1),E('pow',V(0),2),E('pow',2,V(0)),E('pow',3,V(0))]
    bank,_=vector_bank(ordered(sb),srows)
    from cegis87 import refine_affine
    resets=refine_affine(bank,st,tuple(range(len(st))),stats,cap=3)
    from arithmetic87 import apply
    out=[]
    for ex in sorted(set(ratios),key=lambda e:(expr_cost(e),repr(e)))[:cap]:
        for reset in resets[:2]:
            g=Graph((('A',(0,0,a[0]),1),),(
               Edge('A','A',(r,add(c,1),ex),guard=neg(eq(r,c))),
               Edge('A','A',(add(r,1),0,apply(reset,add(r,1),0,0)),guard=eq(r,c))
            ),(('A',x),))
            out.append(g)
    return out[:cap]
