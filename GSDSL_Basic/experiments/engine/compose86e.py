"""Sound restricted graph combinators, compiled to unchanged GS-DSL IR.
No new DSL opcodes. No access to benchmark identifiers or suffixes.
"""
from dataclasses import replace
from itertools import product
from gsdsl_stage7c import Graph, Edge, E, V, N, add, mul, clock
from gsdsl_stage7e import norm

def names(g):
    return sorted({s for s,_,_ in g.seeds}|{e.source for e in g.edges}|{e.target for e in g.edges}|{s for s,_ in g.observations})

def rename(g,p):
    ids={s:p+str(i) for i,s in enumerate(names(g))}
    return Graph(tuple((ids[s],x,w) for s,x,w in g.seeds),
        tuple(replace(e,source=ids[e.source],target=ids[e.target]) for e in g.edges),
        tuple((ids[s],o) for s,o in g.observations))

def union(*graphs):
    gs=[rename(g,'P'+str(i)+'_') for i,g in enumerate(graphs)]
    return Graph(tuple(x for g in gs for x in g.seeds),tuple(e for g in gs for e in g.edges),tuple(o for g in gs for o in g.observations))

def scaled(g,k):
    if type(k)!=int:raise ValueError('integer scale only')
    return Graph(g.seeds,g.edges,tuple((s,norm(mul(k,o))) for s,o in g.observations))

def affine(g,k,b):
    return union(scaled(g,k),clock(b)) if b else scaled(g,k)

def sum_graph(parts,b=0):
    gs=[scaled(g,k) for g,k in parts if k]
    if b or not gs:gs.append(clock(b))
    return union(*gs)

def subst(e,offset=0,level=N):
    if type(e)==int:return e
    op,*args=e
    if op=='reg':return V(args[0]+offset)
    if op=='level':return level
    if op=='arith':return E(op,args[0],subst(args[1],offset,level),args[2])
    return E(op,*(subst(x,offset,level) for x in args))

def arities(g):
    ar={}
    for s,x,w in g.seeds:ar[s]=len(x)
    for e in g.edges:ar[e.target]=len(e.registers)
    return {s:ar.get(s,0) for s in names(g)}

def synchronous(g):
    return isinstance(g,Graph) and all(e.delay==1 and e.bounds is None for e in g.edges)

def hadamard(a,b):
    """Cartesian product of unit-delay range-free graphs.
    At each level token populations are the tensor product; observation is product.
    """
    if not synchronous(a) or not synchronous(b):raise ValueError('restricted tensor domain')
    a,b=rename(a,'A'),rename(b,'B');ar=arities(a)
    def s(x,y):return x+'_'+y
    seeds=tuple((s(x,y),u+v,w*z) for x,u,w in a.seeds for y,v,z in b.seeds)
    es=[]
    for x,y in product(a.edges,b.edges):
        o=ar[x.source]
        es.append(Edge(s(x.source,y.source),s(x.target,y.target),x.registers+tuple(subst(v,o) for v in y.registers),
            norm(mul(x.weight,subst(y.weight,o))),guard=norm(mul(x.guard,subst(y.guard,o)))))
    obs=tuple((s(x,y),norm(mul(u,subst(v,ar[x])))) for x,u in a.observations for y,v in b.observations)
    return Graph(seeds,tuple(es),obs)

def constant_linear(g):
    return (isinstance(g,Graph) and all(not x and type(w)==int and w>=0 for _,x,w in g.seeds)
        and all(not e.registers and e.guard==1 and e.bounds is None and type(e.weight)==int and e.weight>=0 for e in g.edges)
        and all(type(o)==int for _,o in g.observations))

def cauchy(a,b):
    """OGF product on register-free constant weighted graphs, A observations >=0.
    At level n, each A observation launches B; B's zero-lag contribution stays
    in A observation and B's first transitions are injected with positive delay.
    """
    if not constant_linear(a) or not constant_linear(b) or any(o<0 for _,o in a.observations):
        raise ValueError('restricted convolution domain')
    a,b=rename(a,'A'),rename(b,'B');b0=b.terms(1)[0]
    es=list(a.edges)+list(b.edges)
    for s,o in a.observations:
        if not o:continue
        for t,_,w in b.seeds:
            for e in b.edges:
                if e.source==t and w*o*e.weight:
                    es.append(Edge(s,e.target,weight=w*o*e.weight,delay=e.delay))
    # B has no initial seeds; copies begin after A observations.
    return Graph(a.seeds,tuple(es),tuple((s,o*b0) for s,o in a.observations)+b.observations)

def interleave(gs):
    """Phase lift: local index k maps to global q*k+j. Delay and level rewritten."""
    q=len(gs)
    if q<2:raise ValueError('need >=2 phases')
    seeds=[];edges=[];obs=[]
    for j,g in enumerate(gs):
        if not isinstance(g,Graph):raise ValueError('cannot phase-lift a View')
        g=rename(g,'P'+str(j)+'_');level=E('floor',add(N,-j),q)
        if j:
            entry='entry'+str(j);seeds.append((entry,(),1))
            edges.extend(Edge(entry,s,x,weight=w,delay=j) for s,x,w in g.seeds)
        else:seeds.extend(g.seeds)
        for e in g.edges:
            cv=lambda x:subst(x,level=level)
            edges.append(Edge(e.source,e.target,tuple(cv(x) for x in e.registers),cv(e.weight),
                e.delay*q,cv(e.guard),None if e.bounds is None else tuple(cv(x) for x in e.bounds)))
        obs.extend((s,subst(o,level=level)) for s,o in g.observations)
    return Graph(tuple(seeds),tuple(edges),tuple(obs))
