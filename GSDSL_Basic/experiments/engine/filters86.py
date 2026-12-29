"""Infer bounded successor programs from increasing integer sequences."""
from collections import defaultdict
from gsdsl_stage7c import E,V,add,mul,Graph,Edge,evaluate
from gsdsl_stage7d import DOMAIN
from grammar86 import A,ordered
from gsdsl_stage7e import expr_cost,norm
X=V(0)
def neg(e):return add(1,mul(-1,e))
def substitute(e,x):
    if type(e)==int:return e
    if e==X:return x
    if e[0]=='arith':return E('arith',e[1],substitute(e[2],x),e[3])
    return E(e[0],*(substitute(v,x) for v in e[1:]))

def predicates(a,stats):
    # All positives and all skipped integers within observed interval. Do not
    # infer anything about numbers before the observed first or after last.
    if len(a)<10 or a[0]<1 or a[-1]>2000 or not all(x<y for x,y in zip(a,a[1:])):return []
    gaps=[b-a for a,b in zip(a,a[1:])]
    if max(gaps)>24 or a[-1]-a[0]<len(a):return []
    poss=set(a);negatives=[x for x in range(a[0],a[-1]+1) if x not in poss]
    fs=[E('mod',X,q) for q in range(2,17)]
    fs += [A(f,X,b) for f,b in [('prime',0),('tau',0),('phi',0),('sigma',0),('mobius',0),('popcount',0),('digitsum',10),('digitlen',10),('v',2),('v',3),('v',5),('oddpart',0)]]
    # Composed predicates on integer features: parity/residue of digit sums,
    # valuations, and selected affine prime tests.
    for z in (A('popcount',X),A('digitsum',X,10),A('tau',X),A('phi',X),A('oddpart',X)):
        for q in (2,3,4,5):fs.append(E('mod',z,q))
    ps=[E('eq',A('square',A('sqrt',X)),X)] + [A('prime',add(mul(q,X),j)) for q in (2,3) for j in (-1,1)]
    for k in (-4,-2,-1,1,2,4):
        ps.append(A('prime',add(X,k)))
    # Enumerate equality/inequality predicates from values seen at positive examples.
    for e in fs:
        try:v=[evaluate(e,(x,),0) for x in a]
        except DOMAIN:continue
        if len(set(v))==1:ps.append(E('eq',e,v[0]))
        ps.extend((E('le',e,max(v)),E('le',min(v),e)))
        for c in range(-1,11):
            if c not in v:ps.append(neg(E('eq',e,c)))
    ps+= [neg(e) for e in tuple(ps) if e[0]=='eq' or e[0]=='arith']
    # Every predicate must admit every positive; cover all negative examples
    # with a conjunction of at most two. Bitset intersection implements exact constraint.
    masks=defaultdict(list);full=(1<<len(negatives))-1
    for e in ordered(ps):
        try:
            if not all(evaluate(e,(x,),0)==1 for x in a):continue
            m=sum((evaluate(e,(x,),0)!=0)<<j for j,x in enumerate(negatives))
        except DOMAIN:continue
        if m==full:continue
        if len(masks[m])<2:masks[m].append(e)
    stats['filter_predicates']+=sum(map(len,masks.values()))
    out=list(masks.get(0,()))
    items=list(masks.items())
    for i,(m,es) in enumerate(items):
        if m==0:continue
        for n,fs in items[i+1:]:
            if m&n==0:
                out.extend(norm(mul(x,y)) for x in es for y in fs)
    return sorted(set(out),key=lambda e:(expr_cost(e),repr(e)))[:4]

def graph(a,p):
    # Fixed bounded successor. Guards express first-match, not an invented opcode.
    bound=min(48,max(8,2*max(y-x for x,y in zip(a,a[1:]))))
    es=[];prior=[]
    for j in range(1,bound+1):
        y=add(X,j);v=substitute(p,y);guard=norm(mul(v,*prior))
        es.append(Edge('A','A',(y,),guard=guard));prior.append(neg(v))
    return Graph((('A',(a[0],),1),),tuple(es),(('A',X),))
