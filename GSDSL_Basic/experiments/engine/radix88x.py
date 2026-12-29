"""Radix-kernel induction: infer digit-specific integer affine maps from prefix.
No sequence IDs, lookup, or new DSL operators. Bounded digit scanner compiler."""
from itertools import combinations,product
from fractions import Fraction
from math import prod
from collections import Counter
from gsdsl_stage6 import rref
from gsdsl_stage7c import Graph,Edge,View,V,N,E,add,mul
from filter87 import eq,neg,all_of
from gsdsl_stage7d import DOMAIN
from gsdsl_stage7e import norm

def fit_branch(rows,ys,stats):
    # Features: a(n), a(n+1), n. At least 2 surplus equations.
    out=set()
    for k in range(4):
        if len(rows)<k+3:continue
        for ix in combinations(range(3),k):
            mat=[[row[j] for j in ix]+[1,y] for row,y in zip(rows,ys)]
            rr,piv=rref(mat,k+1)
            stats['radix_linear_systems']+=1
            if len(piv)!=k+1:continue
            if any(not any(row[:-1]) and row[-1] for row in rr):continue
            w=[row[-1] for row in rr[:k+1]]
            if any(x.denominator!=1 or abs(x)>64 for x in w):continue
            coeff=[0]*4;coeff[3]=int(w[-1])
            for j,x in zip(ix,w):coeff[j]=int(x)
            if all(sum(x*y for x,y in zip(coeff,row+(1,)))==z for row,z in zip(rows,ys)):out.add(tuple(coeff))
    return sorted(out,key=lambda c:(sum(x!=0 for x in c),sum(abs(x).bit_length() for x in c),c))[:3]

def mat_for(cs,b,r):
    # W(n)=(a(n),a(n+1),n,1)^T; W(bn+r)=M_r W(n).
    p=cs[r]
    if r+1<b:q=cs[r+1]
    else:
        x,y,z,c=cs[0]
        # To compute a(b(n+1)), cannot use a(n+2). Only accept if coefficient zero.
        if y:raise ValueError('kernel not closed')
        q=(0,x,z,z+c)
    return (p,q,(0,0,b,r),(0,0,0,1))

def radix_graph(cs,a0,a1,offset=0,stride=16):
    b=len(cs); mats=[mat_for(cs,b,r) for r in range(b)]
    if sum(x*y for x,y in zip(cs[0],(a0,a1,0,1)))!=a0 or sum(x*y for x,y in zip(cs[1],(a0,a1,0,1)))!=a1:raise ValueError('inconsistent base')
    # H stores index and its value. S stores target index, unprocessed digits,
    # and row-vector coefficients of the accumulated matrix product (LSD first).
    n,q,*v=map(V,range(6));boundary=eq(E('mod',N,stride),0)
    es=[Edge('H','H',(V(0),V(1)),guard=neg(boundary)),Edge('H','S',(add(V(0),1),add(V(0),1),1,0,0,0),guard=boundary)]
    active=neg(boundary);nonzero=neg(eq(q,0))
    for r,M in enumerate(mats):
        w=tuple(norm(add(*(mul(v[i],M[i][j]) for i in range(4) if M[i][j]))) for j in range(4))
        es.append(Edge('S','S',(n,E('floor',q,b),*w),guard=all_of(active,nonzero,eq(E('mod',q,b),r))))
    es.append(Edge('S','H',(n,norm(add(*(mul(v[i],a) for i,a in enumerate((a0,a1)) if a),v[3]))),guard=all_of(active,eq(q,0))))
    return View(Graph((('H',(offset,a0 if offset==0 else a1),1),),tuple(es),(('H',V(1)),('S',0))),stride=stride)

def infer(a,stats,cap=12):
    if len(a)<15 or max(x.bit_length() for x in a)>128:return []
    out=[]
    for off in (0,1):
        d={i+off:x for i,x in enumerate(a)}
        for b in (2,3,4):
            groups=[]
            for r in range(b):
                # n=0 not used for fitting; must satisfy base constraints later.
                ns=[n for n in range(1,max(d)//b+1) if n in d and n+1 in d and b*n+r in d]
                groups.append(fit_branch([(d[n],d[n+1],n) for n in ns],[d[b*n+r] for n in ns],stats))
            if not all(groups):continue
            for cs in product(*groups):
                if cs[0][1]:continue
                # Infer missing a(0) exactly from r=0,1 base equations.
                a1=d[1];vals=[d[0]] if off==0 else []
                if off:
                    for p,q,_,c,target in [(*cs[0],None),(*cs[1],a1)]:
                        den=1-p if target is None else p
                        num=q*a1+c if target is None else target-q*a1-c
                        if den and num%den==0:vals.append(num//den)
                    if not vals:continue
                for a0 in set(vals):
                    try:g=radix_graph(cs,a0,a1,off)
                    except ValueError:continue
                    # Cheap recursion replay before costly graph interpreter.
                    v=[a0,a1]
                    for i in range(2,len(a)+off):
                        n,r=divmod(i,b);p,q,z,c=cs[r]
                        if q and n+1>=len(v):break
                        v.append(p*v[n]+(q*v[n+1] if q else 0)+z*n+c)
                    if tuple(v[off:])!=tuple(a):continue
                    out.append((g,'radix_kernel',cs,off));stats['radix_fits']+=1
                    if len(out)>=cap:return out
    return out
