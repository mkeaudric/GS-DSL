"""Bounded positive realization and succession rules. All acceptance exact.
Matrices use row populations: v(n+1)=v(n)M; future-count vectors are columns.
No inference from held-out values. Finite input never identifies unknown source uniquely.
"""
from itertools import combinations, combinations_with_replacement, product
from fractions import Fraction as Q
from functools import lru_cache
from collections import Counter
from math import gcd
from gsdsl_stage6 import infer_recurrences, rref
from gsdsl_stage7c import Graph,Edge,V,add,mul


def realization(a):
    if len(a)<8 or min(a)<0 or not any(a) or max(x.bit_length() for x in a)>512:return None
    rr=infer_recurrences(a,max_order=5,max_degree=0,extra=3)
    if not rr:return None
    r=rr[0];d=r.order
    c=tuple(Q(-p[0],r.polys[-1][0]) for p in r.polys[:-1])
    # Exact Hankel state x_j=(a_j,...,a_{j+d-1}); shift S.
    return r,c


def linear_coords(basis,targets):
    d=len(basis);k=len(targets)
    rows=[[v[i] for v in basis]+[v[i] for v in targets] for i in range(d)]
    z,piv=rref(rows,d)
    if len(piv)!=d:return None
    cols=tuple(tuple(z[i][d+j] for i in range(d)) for j in range(k))
    if any(x<0 or x.denominator!=1 or x>256 for col in cols for x in col):return None
    return tuple(tuple(map(int,col)) for col in cols)


def redundant_coords(rays,targets,free_cap=32):
    """Rank-d integer cone with d+1 rays. Solve all columns exactly,
    enumerating the single free coordinate; no rounded LP solutions."""
    d=len(rays[0]);k=len(rays)
    if k!=d+1:return None
    rows=[[v[i] for v in rays]+[v[i] for v in targets] for i in range(d)]
    z,piv=rref(rows,k)
    if len(piv)!=d:return None
    f=next(i for i in range(k) if i not in piv);out=[]
    for j in range(len(targets)):
        best=None
        for t in range(free_cap+1):
            col=[0]*k;col[f]=t
            for i,p in enumerate(piv):
                x=z[i][k+j]-t*z[i][f]
                if x<0 or x.denominator!=1 or x>256:break
                col[p]=int(x)
            else:
                best=tuple(col);break
        if best is None:return None
        out.append(best)
    return tuple(out)


def graph(M,initial,obs):
    n=len(M);return Graph(tuple((f'B{i}',(),v) for i,v in enumerate(initial) if v),tuple(Edge(f'B{i}',f'B{j}',weight=w) for i,row in enumerate(M) for j,w in enumerate(row) if w),tuple((f'B{i}',v) for i,v in enumerate(obs)))


def cone(a,rec,c,stats,cap=450):
    d=rec.order
    if d>4 or any(x.denominator!=1 for x in c):return []
    c=tuple(map(int,c));x=tuple(a[:d]);terms=rec.terms(max(len(a),d+12))
    def shift(v):return v[1:]+(sum(i*j for i,j in zip(c,v)),)
    def valid(v):
        for _ in range(12):
            if min(v)<0:return False
            v=shift(v)
        return True
    pool=[]
    def insert(v):
        if not any(v) or min(v)<0:return
        g=gcd(*v);v=tuple(i//g for i in v)
        if v not in pool and valid(v):pool.append(v)
    shifts=[tuple(terms[i:i+d]) for i in range(7)]
    for v in shifts:insert(v)
    for v,w in product(shifts[:5],repeat=2):
        for k in (1,2,3):insert(tuple(i-k*j for i,j in zip(v,w)))
    pool=pool[:15];out=[]
    for basis in combinations(pool,d):
        if stats['cone_bases']>=cap:stats['cone_budget_hit']+=1;break
        stats['cone_bases']+=1
        sol=linear_coords(basis,(x,)+tuple(shift(v) for v in basis))
        if sol is None:continue
        init,*M=sol;obs=tuple(v[0] for v in basis)
        g=graph(M,init,obs);out.append(g)
        if len(out)>=4:break
    # A positive realization may need more states than the Hankel rank.
    # Try one extra ray only when no square nonnegative basis was found.
    if not out and d<=3:
        for rays in combinations(pool[:12],d+1):
            if stats['redundant_cones']>=160:stats['redundant_budget_hit']+=1;break
            stats['redundant_cones']+=1
            sol=redundant_coords(rays,(x,)+tuple(shift(v) for v in rays))
            if sol is None:continue
            init,*M=sol;obs=tuple(v[0] for v in rays)
            out.append(graph(M,init,obs))
            if len(out)>=4:break
    return out


@lru_cache(maxsize=128)
def compositions(total,d):
    if d==1:return ((total,),)
    return tuple((i,)+r for i in range(total+1) for r in compositions(total-i,d-1))

def dot(x,y):return sum(i*j for i,j in zip(x,y))

def matrix_terms(M,n,scale=1):
    v=(scale,)+(0,)*(len(M)-1);a=[]
    for _ in range(n):
        a.append(sum(v));v=tuple(sum(v[i]*M[i][j] for i in range(len(M))) for j in range(len(M)))
    return a


def branching(a,rank,stats,cap=35000,max_row=7):
    # All states count as one object, root starts with a0 identical tokens.
    # Sort nonroot row sums to quotient relabelings; no minimality claim if capped.
    if not a[0] or any(x%a[0] for x in a) or a[1]//a[0]>max_row:return []
    b=tuple(x//a[0] for x in a);out=[]
    for d in range(max(2,rank),4):
        for tail in combinations_with_replacement(range(max_row+1),d-1):
            s=(b[1],)+tail
            if not min(s)*b[1]<=b[2]<=max(s)*b[1]:continue
            for root in compositions(s[0],d):
                if dot(root,s)!=b[2]:continue
                lists=[compositions(i,d) for i in tail]
                for rest in product(*lists):
                    if stats['branch_nodes']>=cap:stats['branch_budget_hit']+=1;return out
                    stats['branch_nodes']+=1
                    M=(root,)+rest
                    if dot(root,tuple(dot(row,s) for row in M))!=b[3]:continue
                    # Counterexamples at successively later levels.
                    v=root;ok=True
                    for y in b[2:]:
                        v=tuple(sum(v[i]*M[i][j] for i in range(d)) for j in range(d))
                        if sum(v)!=y:ok=False;break
                    if not ok:continue
                    # Every state reachable, otherwise trim already handled by smaller d.
                    seen={0}
                    for _ in range(d):seen|={j for i in seen for j,w in enumerate(M[i]) if w}
                    if len(seen)!=d:continue
                    out.append(graph(M,(a[0],)+(0,)*(d-1),(1,)*d))
                    if len(out)>=4:return out
        if out:return out
    return out


def eco_graph(root,mode,p,q,b,c):
    x=V(0);e=[]
    # Families with finite description but unbounded integer labels.
    # grow/reset: k -> p copies of k+1, (q*k+b) copies of k, c copies of root
    # range: k -> [0..k+b] each p times, q copies k+1, c copies root.
    if mode=='grow':
        if p:e.append(Edge('L','L',(add(x,1),),p))
        if q or b:e.append(Edge('L','L',(x,),add(mul(q,x),b)))
    else:
        if p:e.append(Edge('L','L',(V(1),),p,bounds=(0,add(x,b,1))))
        if q:e.append(Edge('L','L',(add(x,1),),q))
    if c:e.append(Edge('L','L',(root,),c))
    return Graph((('L',(root,),1),),tuple(e),(('L',1),))


def eco(a,stats):
    if len(a)<10 or a[0]!=1 or not 1<=a[1]<=16 or min(a)<0:return []
    out=[]
    for mode,root,p,q,b,c in product(('grow','range'),range(4),range(1,3),range(3),range(3),range(3)):
        first=p+q*root+b+c if mode=='grow' else p*(root+b+1)+q+c
        if first!=a[1]:continue
        stats['eco_rules']+=1
        v=Counter({root:1});ok=True
        for y in a[1:]:
            nxt=Counter()
            for k,w in v.items():
                if mode=='grow':nxt[k+1]+=p*w;nxt[k]+=(q*k+b)*w
                else:
                    for j in range(k+b+1):nxt[j]+=p*w
                    nxt[k+1]+=q*w
                nxt[root]+=c*w
            v=+nxt
            if sum(v.values())!=y:ok=False;break
        if ok:
            out.append(eco_graph(root,mode,p,q,b,c))
            if len(out)>=6:break
    return out


def infer(a,stats):
    a=tuple(a);out=[]
    r=realization(a)
    if r:
        rec,c=r;stats['hankel_rank']=rec.order
        out.extend((g,'hankel_cone',rec) for g in cone(a,rec,c,stats))
        if rec.order<=3:out.extend((g,'hidden_branching',rec) for g in branching(a,rec.order,stats))
    out.extend((g,'succession',None) for g in eco(a,stats))
    return out


def minimize(g):
    """Strong weighted bisimulation quotient for register-free unit-delay graphs.
    Partition refinement preserves observations and total outgoing weight to every block.
    Does not find all equivalent linear realizations."""
    if any(x for _,x,w in g.seeds) or any(e.registers or e.guard!=1 or e.delay!=1 or e.bounds is not None or type(e.weight)!=int or e.weight<0 for e in g.edges):raise ValueError('not a constant graph')
    obs=dict(g.observations);states=sorted(set(obs)|{s for s,x,w in g.seeds}|{e.source for e in g.edges}|{e.target for e in g.edges});ix={s:i for i,s in enumerate(states)};n=len(states)
    if any(type(v)!=int for v in obs.values()):raise ValueError('nonconstant observation')
    M=[[0]*n for _ in states];initial=[0]*n
    for e in g.edges:M[ix[e.source]][ix[e.target]]+=e.weight
    for s,x,w in g.seeds:initial[ix[s]]+=w
    def partition(keys):
        ids={};return tuple(ids.setdefault(k,len(ids)) for k in keys)
    b=partition([obs.get(s,0) for s in states])
    while True:
        k=max(b)+1;z=partition([(b[i],tuple(sum(M[i][j] for j in range(n) if b[j]==t) for t in range(k))) for i in range(n)])
        if z==b:break
        b=z
    reps=[b.index(t) for t in range(k)]
    A=tuple(tuple(sum(M[i][j] for j in range(n) if b[j]==t) for t in range(k)) for i in reps)
    return graph(A,tuple(sum(initial[j] for j in range(n) if b[j]==t) for t in range(k)),tuple(obs.get(states[i],0) for i in reps))
