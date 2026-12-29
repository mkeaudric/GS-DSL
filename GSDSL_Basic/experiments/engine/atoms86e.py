"""Reusable atom catalog and exact centered-signature indices.
Catalog generated from grammar, not OEIS data. Observational aliases capped.
"""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from fractions import Fraction
from gsdsl_stage7c import E,V,N,add,mul,Graph,Edge,clock,register
from gsdsl_stage7c2 import source
from gsdsl_stage7e import expr_cost,structure
from gsdsl_stage7d import DOMAIN
from grammar86 import clock_bank, A
from structured86 import radix_features,radix_graph,convolution_features,fnexpr
from latent84 import signature
from compose86e import constant_linear,synchronous,affine
@dataclass(frozen=True)
class Atom:
    graph:Graph
    values:tuple
    cost:int
    family:str

def linear_graph(coefs,seeds):
    n=len(coefs)
    # Population shift: vector (a_n,...,a_{n+r-1}). Last row coefs.
    return Graph(tuple((str(i),(),x) for i,x in enumerate(seeds) if x),
       tuple(Edge(str(i+1),str(i)) for i in range(n-1))+
       tuple(Edge(str(i),str(n-1),weight=c) for i,c in enumerate(coefs) if c),
       (('0',1),))

def conv_graph(f,g,off):
    n=add(N,off+1);d=V(0)
    obs=mul(fnexpr(f,V(1)),fnexpr(g,E('exact',V(0),V(1))))
    seeds=(('A',(),1),)+tuple(('B',(off,j),1) for j in range(1,off+1) if off%j==0)
    return Graph(seeds,(Edge('A','A'),Edge('A','B',(n,d),guard=E('eq',E('mod',n,d),0),bounds=(1,add(n,1)))),(('A',0),('B',obs)))

@lru_cache(maxsize=12)
def atom_bank(m):
    all_atoms=[]
    def push(g,f,v=None,cost=None):
        try:
            v=tuple(g.terms(m)) if v is None else tuple(v)
            if len(v)!=m or len(set(v))<2 or any(x.bit_length()>1024 for x in v):return
            c=structure(source(g))[1] if cost is None else cost
            all_atoms.append(Atom(g,v,c,f))
        except DOMAIN:pass
    # Exact generated clock vectors, avoiding thousands of repeated interpreter runs.
    for v,e in clock_bank(m)[0]:push(clock(e),'clock',v,expr_cost(e)+55)
    for c in product(range(4),repeat=2):
        if not any(c):continue
        for x in product(range(3),repeat=2):
            if any(x):push(linear_graph(c,x),'linear')
    for c in ((1,1,1),(1,0,1),(0,1,1),(1,1,2)):
        for x in ((0,0,1),(0,1,1),(1,1,1),(1,2,3)):push(linear_graph(c,x),'linear')
    # Nonconstant recurrence atoms: small factorial-like growth, Catalan motif.
    for q in (1,2,3):
        for j in (1,2,3):
            g=Graph((('A',(),1),),(Edge('A','A',weight=add(mul(q,N),j)),),(('A',1),))
            push(g,'growth')
    for i in (0,1):
        # Catalan shift: C_{n+1}=(4n+2)/(n+2) C_n.
        v=V(0);k=add(N,i)
        push(register(1,E('exact',mul(v,add(mul(4,k),2)),add(k,2))),'rational_recurrence')
    for b,B,off,drop,v,w in radix_features(m):
        if b>5 or B not in (1,2,3,10) or off>3:continue
        push(radix_graph(b,B,off,drop,1,0,0),'radix',v)
        if drop:push(radix_graph(b,B,off,drop,1,2,0),'radix',tuple(x+2*y for x,y in zip(v,w)))
    for f,g,off,v in convolution_features(m):push(conv_graph(f,g,off),'dirichlet',v)
    # Keep best representative in each capability class, then cap to two
    # per observed vector per class. Not a proof of global equivalence.
    groups=defaultdict(list)
    for a in sorted(all_atoms,key=lambda a:(a.cost,a.family,repr(a.graph))):
        capability=('linear' if constant_linear(a.graph) else 'tensor' if synchronous(a.graph) else 'range')
        k=(a.values,capability)
        if len(groups[k])<2:groups[k].append(a)
    atoms=tuple(a for aa in groups.values() for a in aa)
    tab=defaultdict(list);exact=defaultdict(list)
    for i,a in enumerate(atoms):
        sig,g=signature(a.values)
        if sig is not None:tab[sig].append((i,g))
        exact[a.values].append(i)
    return atoms,dict(tab),dict(exact)

def affine_matches(target,bank,max_scale=16,cap=12):
    atoms,tab,_=bank;s,g=signature(tuple(target));out=[]
    if s is None:
        if len(set(target))==1 and abs(target[0])<=10000:return [(None,0,target[0],55)]
        return []
    for i,z in tab.get(s,()):
        k=Fraction(g,z)
        if k.denominator!=1 or abs(k)>max_scale:continue
        k=int(k);b=target[0]-k*atoms[i].values[0]
        if abs(b)>10000:continue
        out.append((i,k,b,atoms[i].cost+2*abs(k).bit_length()+2*abs(b).bit_length()))
    return sorted(out,key=lambda x:(x[-1],x[0]))[:cap]

def graph_for(match,bank):
    i,k,b,_=match
    return clock(b) if i is None else affine(bank[0][i].graph,k,b)
