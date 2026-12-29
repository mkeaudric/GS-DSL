"""Bounded multi-component induction and multi-stage inverse composition."""
from collections import Counter,defaultdict
from dataclasses import dataclass
from itertools import product
from math import isqrt
from functools import lru_cache
from gsdsl_stage7c import Graph,View,clock,compile_rule
from gsdsl_stage7c2 import source,parse
from gsdsl_stage7e import structure
from gsdsl_stage7d import Candidate,DOMAIN
from gsdsl_stage6d import TRANSFORMS,inverse,forward
from gsdsl_stage6e import canonical,catalog
from gsdsl_stage6 import infer_recurrences
from atoms86e import atom_bank,affine_matches,graph_for
from compose86e import sum_graph,affine,hadamard,cauchy,interleave,synchronous,constant_linear
from outcome82 import candkey

def rank_mod4(a,p=1009):
    # Necessary condition for constant-coefficient recurrence order <=3:
    # the leading 4x4 Hankel determinant vanishes mod p. Not sufficient.
    if len(a)<7:return 4
    M=[[a[i+j]%p for j in range(4)] for i in range(4)]
    r=0
    for j in range(4):
        i=next((i for i in range(r,4) if M[i][j]),None)
        if i is None:continue
        M[i],M[r]=M[r],M[i]
        inv=pow(M[r][j],-1,p)
        for i in range(r+1,4):
            if M[i][j]:
                v=M[i][j]*inv%p
                for k in range(j+1,4):M[i][k]=(M[i][k]-v*M[r][k])%p
        r+=1
    return r

def deconv(a,b):
    if not b[0]:return None
    out=[]
    for i,x in enumerate(a):
        s=x-sum(b[j]*out[i-j] for j in range(1,i+1))
        if s%b[0]:return None
        q=s//b[0]
        if q.bit_length()>1024:return None
        out.append(q)
    return tuple(out)

@dataclass(frozen=True)
class Proposal:
    cost:int
    family:str
    graph:Graph
    factors:tuple=()

def pair_search(a,bank,stats,cap=18,product_search=True):
    atoms=bank[0];summ=[];prod=[];conv=[]
    # Record descriptors first; materialize only a cost-bounded shortlist.
    for i,x in enumerate(atoms):
        v=x.values
        for k in (-2,-1,1,2):
            t=tuple(z-k*u for z,u in zip(a,v));stats['sum_queries']+=1
            for j,l,b,cost in affine_matches(t,bank,cap=3):
                if j is None or j==i:continue
                # equivalent ordering can be generated twice; dedup descriptors later.
                summ.append((x.cost+cost+2*abs(k).bit_length(),i,k,j,l,b))
        if product_search and synchronous(x.graph) and all(v):
            for bias in (0,-1,1):
                r=tuple(z-bias for z in a);stats['hadamard_queries']+=1
                if any(z%u for z,u in zip(r,v)):continue
                q=tuple(z//u for z,u in zip(r,v))
                for mt in affine_matches(q,bank,cap=6):
                    j,k,b,cost=mt
                    if j is None or not synchronous(atoms[j].graph):continue
                    prod.append((x.cost+cost,i,j,k,b,bias))
        if product_search and constant_linear(x.graph) and all(o>=0 for _,o in x.graph.observations) and v[0]:
            stats['cauchy_queries']+=1;r=deconv(a,v)
            if r is None:continue
            for mt in affine_matches(r,bank,cap=8):
                j,k,b,cost=mt
                if j is None or not constant_linear(atoms[j].graph):continue
                conv.append((x.cost+cost,i,j,k,b))
    # Distinct symmetric additive descriptors; preserve multiple factorizations
    # up to a per-lane cap, not just one program per prefix.
    seen=set();selected=[]
    for cost,i,k,j,l,b in sorted(summ):
        key=(tuple(sorted(((i,k),(j,l)))),b)
        if key in seen:continue
        seen.add(key);selected.append(Proposal(cost,'sum',sum_graph([(atoms[i].graph,k),(atoms[j].graph,l)],b),(atoms[i].family,atoms[j].family)))
        if len(selected)>=cap:break
    seen=set()
    for cost,i,j,k,b,bias in sorted(set(prod)):
        key=(tuple(sorted((i,j))),k,b,bias) if b==0 else (i,j,k,b,bias)
        if key in seen:continue
        seen.add(key)
        # Applying a constant affine map to second factor uses a disjoint clock.
        g=hadamard(atoms[i].graph,affine(atoms[j].graph,k,b))
        selected.append(Proposal(cost,'hadamard',affine(g,1,bias),(atoms[i].family,atoms[j].family)))
        if len(seen)>=cap:break
    seen=set()
    for cost,i,j,k,b in sorted(set(conv)):
        key=(tuple(sorted((i,j))),k,b) if b==0 else (i,j,k,b)
        if key in seen:continue
        seen.add(key)
        selected.append(Proposal(cost,'cauchy',cauchy(atoms[i].graph,affine(atoms[j].graph,k,b)),(atoms[i].family,atoms[j].family)))
        if len(seen)>=cap:break
    stats['sum_matches']+=len(summ);stats['hadamard_matches']+=len(prod);stats['cauchy_matches']+=len(conv)
    return selected

def triad_search(a,bank,stats,resolve,cap=8):
    """Bounded three-atom decomposition. Pick residuals by observed bit cost;
    reuse pair subproblem solver. No exhaustive cubic combinatorial search."""
    anchors=[]
    for i,x in enumerate(bank[0]):
        for k in (-1,1):
            r=tuple(z-k*u for z,u in zip(a,x.values))
            sc=sum(u.bit_length() for u in r)
            anchors.append((sc,x.cost,i,k,r))
    seen=set();out=[]
    for _,cost,i,k,r in sorted(anchors):
        if r in seen:continue
        seen.add(r)
        if len(seen)>cap:break
        stats['triad_anchors']+=1
        for p in resolve(r,'pair')[:4]:
            out.append(Proposal(cost+p.cost,'triad',sum_graph([(bank[0][i].graph,k),(p.graph,1)]),(bank[0][i].family,)+p.factors))
    return out

def residual_search(a,bank,stats,cap=12):
    # Re-synthesize an unknown recurrent component after subtracting a known atom.
    # Cheap modular necessary filter before exact rational inference.
    atoms=bank[0];possible=[]
    if len(a)<11 or max(x.bit_length() for x in a)>512:return []
    for i,x in enumerate(atoms):
        for k in (-1,1):
            r=tuple(z-k*u for z,u in zip(a,x.values));stats['rank_prefilters']+=1
            if max(z.bit_length() for z in r)>512 or rank_mod4(r)>3:continue
            possible.append((x.cost+sum(z.bit_length() for z in r[:3]),i,k,r))
    stats['rank_survivors']+=len(possible);out=[];seen=set()
    for _,i,k,r in sorted(possible):
        if r in seen:continue
        seen.add(r)
        if len(seen)>cap:break
        stats['residual_inferences']+=1
        for rule in infer_recurrences(r,max_order=3,max_degree=0):
            g=compile_rule(rule)
            if not isinstance(g,Graph):continue
            out.append(Proposal(atoms[i].cost+rule.cost(),'residual_recurrence',sum_graph([(atoms[i].graph,k),(g,1)]),(atoms[i].family,'learned_recurrence')))
    return out

def simple(a,stats,cap=4):
    # Exact affine atoms and an inferred low-order recurrence; reusable across phases/nodes.
    bank=atom_bank(len(a));out=[]
    for mt in affine_matches(a,bank,cap=cap):
        g=graph_for(mt,bank);out.append(Proposal(mt[-1],'atom',g,('affine_atom',)))
    if len(a)>=7 and max(x.bit_length() for x in a)<=512:
        for rule in infer_recurrences(a,max_order=3,max_degree=0):
            g=compile_rule(rule)
            if isinstance(g,Graph):out.append(Proposal(rule.cost(),'recurrence',g,('learned_recurrence',)))
    return sorted(out,key=lambda x:(x.cost,repr(x.graph)))[:cap]

def phases(a,stats,resolve,cap=18):
    out=[]
    for q in (2,3):
        if len(a)//q<6:continue
        parts=[resolve(a[j::q],'simple')[:3] for j in range(q)];stats['phase_subproblems']+=q
        if not all(parts):continue
        for ps in sorted(product(*parts),key=lambda ps:sum(p.cost for p in ps))[:cap]:
            out.append(Proposal(sum(p.cost for p in ps),'interleave',interleave([p.graph for p in ps]),tuple(p.family for p in ps)))
    return out

def deep_paths(a,stats,depth=3,width=4):
    """Enumerate canonical paths at depth <=3, cheap exact-atom filter over all
    valid nodes; only top-width nodes per layer receive expensive induction.
    Cache prefix inversion, never equate distinct paths by observed vector alone.
    """
    ca={():a};limit=min(2048,max(x.bit_length() for x in a)+8*len(a))
    def get(p):
        if p in ca:return ca[p]
        stats['inverse_attempts']+=1
        v=get(p[:-1]);w=None
        if v is not None:
            try:
                x=inverse(v,p[-1])
                if max(z.bit_length() for z in x)<=limit and forward(x,p[-1])==v:w=x
            except DOMAIN:pass
        ca[p]=w;return w
    bank=atom_bank(len(a));lookup={};by=defaultdict(list);hits=defaultdict(list)
    for p in catalog(depth).paths:
        b=get(p)
        if b is None:continue
        stats['valid_paths']+=1;d=len(p);score=sum(x.bit_length() for x in b)
        by[d].append((score,p,b))
        if b not in lookup:lookup[b]=affine_matches(b,bank,cap=4)
        else:stats['atom_cache_hits']+=1
        for mt in lookup[b]:
            hits[d].append((mt[-1]+8*d,score,p,b,mt))
    for d in range(1,depth+1):
        # Keep cheap matches on many more paths than expensive subproblems.
        matched=sorted(hits[d])[:48];stats['deep_atom_hits']+=len(hits[d])
        stats['deep_atom_pruned']+=max(0,len(hits[d])-len(matched))
        prefixes=Counter();layer=[]
        for _,p,b in sorted(by[d]):
            if prefixes[b]>=2:continue
            prefixes[b]+=1;layer.append((p,b))
            if len(layer)>=width:break
        stats['beam_nodes']+=len(layer)
        yield d,matched,layer

def discover(a,h=10,depth=3,width=4,lanes=('decompose','residual','interleave','deep','square','triad')):
    a=tuple(a);m=len(a);stats=Counter();out={};memo={}
    if m<10 or max(x.bit_length() for x in a)>1024:return [],dict(stats)
    def subproblem(v,kind):
        key=(v,kind)
        if key in memo:stats['memo_hits']+=1;return memo[key]
        stats['memo_misses']+=1
        if kind=='simple':ps=simple(v,stats)
        elif kind=='pair':ps=pair_search(v,atom_bank(len(v)),stats,product_search=False)
        else:raise ValueError(kind)
        memo[key]=ps;return ps
    def push(p,path=(),family=None,local=a):
        try:
            raw=tuple(p.graph.terms(m+h))
            if raw[:m]!=local or len(raw)!=m+h:stats['execution_rejected']+=1;return
            g=View(p.graph,path) if path else p.graph;text=source(g);v=tuple(parse(text).terms(m+h))
            if v[:m]!=a or len(v)!=m+h or max(x.bit_length() for x in v)>16384:stats['execution_rejected']+=1;return
            c=Candidate(text,v[m:],p.family,path);f=family or p.family
            d=dict(program=text,prediction=list(c.prediction),family='86E:'+f,path=list(path),
                bits=structure(text)[1],source_bits=c.bits,factors=list(p.factors))
            key=tuple(d['prediction']);old=out.get(key)
            if old is None or candkey(d)<candkey(old):out[key]=d
            stats['verified_programs']+=1;stats['verified_'+f]+=1
        except DOMAIN:stats['domain_rejected']+=1
    bank=atom_bank(m);stats['atoms']=len(bank[0])
    if 'decompose' in lanes:
        ps=pair_search(a,bank,stats)
        for p in ps:push(p)
    else:ps=[]
    if 'triad' in lanes and not any(p.family=='sum' for p in ps):
        for p in triad_search(a,bank,stats,subproblem):push(p)
    if 'residual' in lanes:
        for p in residual_search(a,bank,stats):push(p)
    if 'interleave' in lanes:
        for p in phases(a,stats,subproblem):push(p)
    if 'square' in lanes and min(a)>=0:
        r=tuple(isqrt(x) for x in a)
        if all(x*x==y for x,y in zip(r,a)):
            stats['square_subproblems']+=1
            for p in subproblem(r,'simple')+subproblem(r,'pair')[:12]:
                if synchronous(p.graph):
                    try:push(Proposal(2*p.cost,'square_composed',hadamard(p.graph,p.graph),p.factors))
                    except DOMAIN:pass
    if 'deep' in lanes:
        for d,matches,layer in deep_paths(a,stats,depth,width):
            for cost,_,path,b,mt in matches:
                push(Proposal(cost,'atom',graph_for(mt,bank),('affine_atom',)),path,'deep_atom',b)
            for path,b in layer:
                for p in subproblem(b,'simple'):push(p,path,'deep_atom',b)
            # One residual pair search per non-root layer, on top-ranked node.
            if layer:
                path,b=layer[0]
                for p in subproblem(b,'pair')[:18]:push(p,path,'deep_sum',b)
    return sorted(out.values(),key=candkey),dict(stats)
