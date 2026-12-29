"""Counterexample-guided Boolean filter inference and compact bounded scan.
All search predicates are 0/1 expressions in the existing graph IR.
"""
from collections import Counter,defaultdict
from math import ceil,gcd
from itertools import product
from gsdsl_stage7c import Graph,Edge,View,E,V,N,add,mul,evaluate
from gsdsl_stage7d import DOMAIN
from gsdsl_stage7e import norm,expr_cost
from grammar86 import A,ordered
from filters86 import substitute,neg
X=V(0)
def eq(a,b):return E('eq',a,b)
def le(a,b):return E('le',a,b)
def all_of(*es):return norm(mul(*es))
def any_of(*es):return norm(neg(all_of(*(neg(e) for e in es))))

def scanner(initial,p,bound,block=4):
    """One block per microstep. First match locks until next stride boundary.
    Failure after stride*block tested integers abstains (zero sampled state).
    No new opcode. Size O(block^2) independently of bound, stride <=100.
    """
    if not 1<=block<=6 or not 1<=bound<=100*block:raise ValueError('scanner bound')
    stride=ceil(bound/block);boundary=eq(E('mod',N,stride),0)
    es=[Edge('H','H',(X,),guard=neg(boundary))]
    for s,active in [('H',boundary),('S',neg(boundary))]:
        # stride=1 has no S continuation; failure is terminal on next sampled level.
        prior=[]
        for j in range(1,block+1):
            y=add(X,j);v=substitute(p,y)
            es.append(Edge(s,'H',(y,),guard=all_of(active,v,*prior)))
            prior.append(neg(v))
        es.append(Edge(s,'S',(add(X,block),),guard=all_of(active,*prior)))
    return View(Graph((('H',(initial,),1),),tuple(es),(('H',X),('S',0))),stride=stride)

def primitive_features():
    # A bounded typed arithmetic grammar. Arg domain is checked before search.
    out=[E('mod',X,q) for q in range(2,33)]
    for op in ('prime','tau','phi','sigma','mobius','popcount','oddpart','sqrt'):
        out.append(A(op,X))
    for b in (2,3,5,7,10):
        for op in ('digitsum','digitlen','firstdigit','reverse','v'):
            out.append(A(op,X,b))
    for u in (A('popcount',X),A('digitsum',X,10),A('tau',X),A('phi',X),A('sigma',X),A('reverse',X,10),A('oddpart',X)):
        for q in (2,3,4,5,7,10):out.append(E('mod',u,q))
    out += [E('mod',A('digitsum',X,10),q) for q in (6,9)]
    return ordered(out)

def atomic_masks(xs,labels,stats):
    """Atomic guards and their truth bitsets for the complete observed interval.
    Include residue membership and simple binary comparisons between features."""
    full=(1<<len(xs))-1;pos=sum(y<<i for i,y in enumerate(labels));out={}
    def keep(e,mask):
        if mask in (0,full):return
        # Keep one minimum-cost expression per mask; finite observational quotient.
        k=(expr_cost(e),repr(e))
        if mask not in out or k<out[mask][0]:out[mask]=(k,e)
    def push(e,mask):
        keep(e,mask);keep(neg(e),full^mask)
    for e in primitive_features():
        try:v=[evaluate(e,(x,),0) for x in xs]
        except DOMAIN:continue
        groups=defaultdict(int)
        for i,z in enumerate(v):groups[z]|=1<<i
        # Threshold/equality guards for <=16 distinct values, common values otherwise.
        items=sorted(groups.items(),key=lambda kv:(-kv[1].bit_count(),kv[0]))[:24]
        for z,mask in items:
            push(eq(e,z),mask)
            if len(groups)<=24:push(le(e,z),sum(m for t,m in groups.items() if t<=z))
        # General membership: only residues/classes homogeneous on full interval.
        if 2<=len(groups)<=32:
            good=sorted(z for z,m in groups.items() if m&pos and not m&~pos)
            bad=sorted(z for z,m in groups.items() if m&~pos and not m&pos)
            for zz in (good,bad):
                if 1<=len(zz)<=8:
                    push(any_of(*(eq(e,z) for z in zz)),sum(groups[z] for z in zz))
    es=[eq(A('square',A('sqrt',X)),X),eq(A('reverse',X,10),X),eq(A('digitsum',X,10),A('popcount',X)),
        eq(E('mod',X,A('digitsum',X,10)),0)]
    es += [A('prime',add(mul(q,X),j)) for q in (1,2,3,4,6) for j in (-2,-1,1,2)]
    es += [eq(E('gcd',X,q),1) for q in (6,10,12,30,60,210)]
    es += [eq(E('mod',A('sigma',X),X),0),eq(A('phi',X),A('tau',X)),eq(E('mod',X,A('tau',X)),0)]
    for e in es:
        try:push(e,sum((evaluate(e,(x,),0)!=0)<<i for i,x in enumerate(xs)))
        except DOMAIN:pass
    stats['atomic_masks']+=len(out)
    return [(mask,e,k[0]) for mask,(k,e) in out.items()]

def cegis_bool(atoms,truth,full,stats,depth=3,beam=96):
    """CEGIS with explicit active example constraints and full counterexamples.
    At each iteration synthesize a bounded Boolean expression for active subset.
    If wrong, add a missing positive and/or incorrect negative. Beam over
    AND/OR expression size up to depth+1. Each full mask kept once per layer.
    """
    pos=[i for i in range(full.bit_length()) if truth>>i&1];ne=[i for i in range(full.bit_length()) if not truth>>i&1]
    if not ne: return []
    def spread(v,k=4):return [v[i*(len(v)-1)//(k-1)] for i in range(k)]
    active=sum(1<<i for i in set(spread(pos)+spread(ne)))
    # Full mask semantics available for verification and dedup; search score only active.
    ans=[];seen=set()
    for it in range(9):
        stats['cegis_iterations']+=1
        def score(item):
            m,e,c=item;return ((m^truth)&active).bit_count(),c,repr(e)
        pool=sorted(atoms,key=score)[:beam];layers=list(pool)
        for level in range(depth-1):
            proposals={}
            for m,e,c in pool:
                for n,f,d in layers:
                    for op,t in ((0,m&n),(1,m|n)):
                        if t==m or t==n:continue
                        cost=c+d+3
                        if t in proposals and proposals[t][2]<=cost:continue
                        u=all_of(e,f) if op==0 else any_of(e,f)
                        proposals[t]=(t,u,cost)
            stats['boolean_proposals']+=len(proposals)
            layers=sorted(proposals.values(),key=score)[:beam]
            pool=sorted(pool+layers,key=score)[:beam]
            if not layers:break
        fit=[x for x in pool if not ((x[0]^truth)&active)]
        exact=[e for m,e,c in fit if m==truth]
        if exact:
            ans.extend(exact);break
        if not fit:
            stats['cegis_budget_exhausted']+=1;break
        m,e,c=fit[0];err=m^truth
        if (m,active) in seen:break
        seen.add((m,active))
        for bad in (err&truth,err&~truth):
            if bad:
                active|=bad&-bad;stats['counterexamples']+=1
    return sorted(set(ans),key=lambda e:(expr_cost(e),repr(e)))[:4]

def periodic(a,stats):
    """Detect a periodic membership rule for all integer labels in interval.
    Require >=2 full periods. Compile an exact residue-cycle successor (one
    register update per term), avoiding bounded scan entirely in this domain."""
    low,high=a[0],a[-1];ss=set(a);span=high-low+1
    out=[]
    for q in range(2,min(128,span//2)+1):
        yes={x%q for x in a};no={x%q for x in range(low,high+1) if x not in ss}
        if yes&no or len(yes)==q or not yes:continue
        rs=sorted(yes);gaps=[(rs[(i+1)%len(rs)]-r)%q or q for i,r in enumerate(rs)]
        if len(rs)>32:continue
        stats['periodic_matches']+=1
        g=Graph((('P'+str(rs.index(low%q)),(low,),1),),tuple(Edge('P'+str(i),'P'+str((i+1)%len(rs)),(add(X,g),)) for i,g in enumerate(gaps)),tuple(('P'+str(i),X) for i in range(len(rs))))
        out.append(g)
        if len(out)>=3:break
    return out

def infer(a,stats,beam=64):
    if len(a)<10 or a[0]<1 or a[-1]>4500 or not all(x<y for x,y in zip(a,a[1:])):return []
    gaps=[y-x for x,y in zip(a,a[1:])];mx=max(gaps)
    if mx>240 or a[-1]-a[0]<len(a):return []
    out=[(g,'periodic_filter') for g in periodic(a,stats)]
    if out:return out
    xs=list(range(a[0],a[-1]+1));s=set(a);labels=[int(x in s) for x in xs]
    truth=sum(y<<i for i,y in enumerate(labels));full=(1<<len(xs))-1
    atoms=atomic_masks(xs,labels,stats)
    # First cheapest exact unary predicate, then active-example AND/OR synthesis.
    exact=[e for m,e,c in atoms if m==truth]
    ps=sorted(exact,key=lambda e:(expr_cost(e),repr(e)))[:4] or cegis_bool(atoms,truth,full,stats,beam=beam)
    for p in ps:
        bound=min(400,max(32,3*mx))
        out.append((scanner(a[0],p,bound,4),'scan_filter'))
    return out
