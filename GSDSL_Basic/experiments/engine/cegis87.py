"""Example refinement for piecewise register recurrences and index classifiers."""
from collections import Counter
from fractions import Fraction
from math import gcd,lcm
from gsdsl_stage7c import Graph,Edge,E,V,N,add,mul,clock,evaluate
from gsdsl_stage7d import DOMAIN
from gsdsl_stage7e import norm,expr_cost
from grammar86 import A,ordered,vector_bank,register_grammar,fit
from filter87 import eq,le,neg,all_of,atomic_masks,cegis_bool,substitute

def refine_affine(bank,target,indices,stats,cap=3,pairs=False):
    """CEGIS: fit a provisional affine expression on selected rows, replay all
    rows numerically, add a mismatching row and re-synthesize. Full vector
    evaluation is prefix-only. No unobserved parameters are fitted."""
    if len(indices)<4:return []
    indices=tuple(indices);target=tuple(target)
    # Start with 4 evenly spaced rows; preserve at least two surplus examples.
    active=sorted({indices[j*(len(indices)-1)//3] for j in range(4)})
    out=[]
    for it in range(6):
        stats['reg_cegis_iterations']+=1
        # Fit exact single-feature affine solutions directly (no interpolation).
        proposals=[]
        for v,e in bank:
            i=active[0];j=next((k for k in active if v[k]!=v[i]),None)
            if j is None:continue
            p=Fraction(target[j]-target[i],v[j]-v[i]);b=Fraction(target[i])-p*v[i]
            q=lcm(p.denominator,b.denominator);u=int(p*q);c=int(b*q)
            if q>32 or abs(u)>128 or abs(c)>10000:continue
            if all(u*v[k]+c==q*target[k] for k in active):
                proposals.append((norm(E('exact',add(mul(u,e),c),q)),v,u,c,q))
        if len({target[i] for i in active})==1:
            proposals.append((target[active[0]],tuple(0 for _ in target),0,target[active[0]],1))
        proposals.sort(key=lambda p:(expr_cost(p[0]),repr(p[0])))
        mismatch=None
        for e,v,u,c,q in proposals:
            bad=next((k for k in indices if u*v[k]+c!=q*target[k]),None)
            if bad is None:
                if e not in out:out.append(e)
                if len(out)>=cap:return out
            elif mismatch is None:mismatch=bad
        if out:return out
        if mismatch is None:break
        active.append(mismatch);active.sort();stats['reg_counterexamples']+=1
    if pairs and len(indices)>=7:
        # Exact sparse pair fallback on all constraints for sufficiently sampled leaves.
        b=[(tuple(v[i] for i in indices),e) for v,e in bank]
        out=fit(b,[target[i] for i in indices],stats,cap=cap)
    return out

def partition_guards(rows,r):
    """Typed partition templates; all branches need >=4 observed transitions.
    Split residue classes of level or state, or two-way arithmetic property."""
    out=[]
    bases=[N]+[V(i) for i in range(r)]
    for z in bases:
        for q in (2,3,4,5):
            g=tuple(eq(E('mod',z,q),i) for i in range(q))
            out.append(g)
    for z in bases[1:]:
        ps=[A('prime',z),eq(A('popcount',z),1),eq(E('mod',A('digitsum',z,10),2),0),
            le(z,0),le(z,1),le(z,2),le(z,5),eq(E('gcd',z,6),1)]
        if r>=2:ps += [le(z,V(r-1)),eq(z,V(r-1))]
        out.extend((p,neg(p)) for p in ps)
    for g in out:
        try:parts=[tuple(i for i,(x,n) in enumerate(rows) if evaluate(p,x,n)) for p in g]
        except DOMAIN:continue
        if all(len(ix)>=4 for ix in parts) and sum(map(len,parts))==len(rows):yield g,parts

def infer(a,stats,cap=12):
    out=[]
    for r in (1,2,3):
        if len(a)-r<9:continue
        rows=[(tuple(a[i:i+r]),i) for i in range(len(a)-r)];target=a[r:]
        base=register_grammar(r);features=ordered(base+tuple(E('pow',x,3) for x in (N,)+tuple(V(i) for i in range(r))))
        bank,_=vector_bank(features,rows);seen=set()
        for gs,parts in partition_guards(rows,r):
            key=tuple(sorted(parts))
            if key in seen:continue
            seen.add(key);stats['partition_trials']+=1
            if len(seen)>18:break
            parts_expr=[refine_affine(bank,target,ix,stats,cap=2,pairs=r==1) for ix in parts]
            if not all(parts_expr) or len(set(x[0] for x in parts_expr))==1:continue
            from itertools import product
            for es in list(product(*parts_expr))[:4]:
                g=Graph((('P',tuple(a[:r]),1),),tuple(Edge('P','P',tuple(V(i) for i in range(1,r))+(e,),guard=p) for p,e in zip(gs,es)),(('P',V(0)),))
                out.append(g)
                if len(out)>=cap:return out
    return out

def binary_clock(a,stats,beam=56):
    vals=sorted(set(a))
    if len(vals)!=2 or len(a)<10:return []
    bit=[int(x==vals[1]) for x in a];truth=sum(b<<i for i,b in enumerate(bit));full=(1<<len(a))-1
    out=[]
    # index offset not inferred from OEIS metadata.
    for start in (1,2,0,3):
        xs=range(start,start+len(a));atoms=atomic_masks(xs,bit,stats)
        exact=sorted((e for mask,e,c in atoms if mask==truth),key=lambda e:(expr_cost(e),repr(e)))
        ps=exact[:2] or cegis_bool(atoms,truth,full,stats,beam=beam)[:2]
        out += [clock(add(vals[0],mul(vals[1]-vals[0],substitute(p,add(N,start))))) for p in ps]
        if len(out)>=4:break
    return out[:4]
