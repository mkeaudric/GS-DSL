"""Budgeted typed recursive composition over Graph-only children.
Views are allowed only at the root; graph-only operations are explicitly typed.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import product
from math import isqrt
from gsdsl_stage7c import Graph,Edge,View,E,V,N,add,compile_rule
from gsdsl_stage7d import DOMAIN
from gsdsl_stage7e import structure
from gsdsl_stage7c2 import source
from gsdsl_stage6 import infer_recurrences
from gsdsl_stage6d import inverse,forward
from compose86e import sum_graph,hadamard,affine,interleave,synchronous,rename,subst
from atoms86e import atom_bank
from discover86e import simple,pair_search,Proposal

def warmup(prefix,g):
    """Finite transient in old DSL; delayed seeds and local level shift.
    Only graph children supported; no nested View or dynamic call."""
    if not isinstance(g,Graph):raise ValueError('graph child required')
    k=len(prefix)
    if not k:return g
    g=rename(g,'T');local=add(N,-k)
    es=[Edge('start','P'+str(i),delay=i) for i in range(1,k)]
    es+= [Edge('start',s,x,weight=w,delay=k) for s,x,w in g.seeds]
    def cv(x):return subst(x,level=local)
    es += [Edge(e.source,e.target,tuple(cv(x) for x in e.registers),cv(e.weight),e.delay,cv(e.guard),
               None if e.bounds is None else tuple(cv(x) for x in e.bounds)) for e in g.edges]
    obs=[('start',prefix[0])]+[('P'+str(i),x) for i,x in enumerate(prefix[1:],1)]
    obs += [(s,cv(o)) for s,o in g.observations]
    return Graph((('start',(),1),),tuple(es),tuple(obs))

@dataclass
class Tree:
    graph:Graph
    op:str
    nodes:int=1
    depth:int=0
    def cost(self):return structure(source(self.graph))[1]

class Search:
    def __init__(self,stats,budget=20,width=3):
        self.stats=stats;self.budget=budget;self.width=width;self.cache={}
    def solve(self,v,d=2,root=False):
        v=tuple(v)
        key=(v,d,root)
        if key in self.cache:self.stats['tree_cache_hits']+=1;return self.cache[key]
        if self.budget<=0 or len(v)<6 or max(x.bit_length() for x in v)>512:return []
        self.budget-=1;self.stats['tree_calls']+=1;out=[]
        def save(g,op,nodes=1,depth=0):
            try:
                if tuple(g.terms(len(v)))==v:out.append(Tree(g,op,nodes,depth))
            except DOMAIN:pass
        if not root:
            for p in simple(v,self.stats,cap=3):save(p.graph,p.family)
            if not out and len(v)>=8:
                for p in pair_search(v,atom_bank(len(v)),self.stats,cap=4):
                    save(p.graph,p.family,3,1)
            if out:
                out=sorted(out,key=lambda z:(z.cost(),z.op))[:self.width]
                self.cache[key]=out;return out
        if d>0:
            # Interleaving is data-directed and solved recursively in each phase.
            for q in (2,3,4):
                if len(v)//q<6:continue
                parts=[]
                for j in range(q):
                    p=self.solve(v[j::q],d-1)
                    if not p:break
                    parts.append(p[:2])
                if len(parts)!=q:continue
                for tt in list(product(*parts))[:4]:
                    save(interleave([x.graph for x in tt]),'phase_tree',1+sum(x.nodes for x in tt),1+max(x.depth for x in tt))
            if min(v)>=0:
                u=tuple(isqrt(x) for x in v)
                if u!=v and all(x*x==y for x,y in zip(u,v)):
                    for t in self.solve(u,d-1):
                        if synchronous(t.graph):save(hadamard(t.graph,t.graph),'square_tree',1+2*t.nodes,1+t.depth)
            # Anchored product or sum with a recursively inferred residual.
            # Rank by bit-cost, keep distinct residuals; not an exhaustive tree enumerator.
            if not out and len(v)>=10 and self.budget>0:
                bank=atom_bank(len(v));prods=[];sums=[]
                for x in bank[0]:
                    w=x.values
                    if synchronous(x.graph) and all(w) and all(y%z==0 for y,z in zip(v,w)):
                        u=tuple(y//z for y,z in zip(v,w))
                        if u!=v:prods.append((sum(y.bit_length() for y in u),x.cost,x,u))
                    for k in (-1,1):
                        u=tuple(y-k*z for y,z in zip(v,w));sums.append((sum(y.bit_length() for y in u),x.cost,x,u,k))
                for lane,options in [('mul',prods),('sum',sums)]:
                    seen=set()
                    for opt in sorted(options,key=lambda x:(x[0],x[1],repr(x[2].graph))):
                        atom,u=opt[2:4]
                        if u in seen:continue
                        seen.add(u)
                        if len(seen)>3 or self.budget<=0:break
                        for t in self.solve(u,d-1):
                            if lane=='mul':
                                if not synchronous(t.graph):continue
                                g=hadamard(atom.graph,t.graph)
                            else:g=sum_graph([(atom.graph,opt[4]),(t.graph,1)])
                            save(g,lane+'_tree',2+t.nodes,1+t.depth)
        out=sorted(out,key=lambda z:(z.cost(),z.op))[:self.width];self.cache[key]=out
        return out

def transient(a,stats):
    a=tuple(a);out=[]
    # bounded initial exceptions all fully charged in source. A longer warmup
    # is only permitted for an observed leading zero run.
    for path in ((),('euler',)):
        try:v=inverse(a,'euler') if path else a
        except DOMAIN:continue
        if path and forward(v,'euler')!=a:continue
        k0=next((i for i,x in enumerate(v) if x!=0),len(v))
        ks=(1,2) if not 2<k0<=8 else (1,2,k0)
        for k in ks:
            if len(v)-k<10:continue
            for p in simple(v[k:],stats,cap=2):
                g=warmup(v[:k],p.graph)
                out.append((View(g,path) if path else g,'transient_gf' if path else 'transient'))
                stats['warmup_proposals']+=1
    return out
