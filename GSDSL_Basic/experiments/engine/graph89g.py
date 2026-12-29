"""Integer linear realization and bounded multi-type generating-tree induction.

No dataset keys occur in either search. All arithmetic and matching are exact.
The prefix index is generated solely from a fixed production grammar.
"""
from collections import defaultdict,Counter
from functools import lru_cache
from itertools import product
from fractions import Fraction
from gsdsl_stage6 import rref, Recurrence
from gsdsl_stage7c import Graph, Edge, E, V, add, mul
from gsdsl_stage7c2 import source,parse
from graph89 import graph
from dataclasses import dataclass

def modular_complexity(a,prime=1000000007):
    """Berlekamp-Massey over a prime field. Integer recurrences reduce mod p."""
    C=[1];B=[1];L=0;m=1;b=1
    for n,u in enumerate(a):
        d=(u+sum(C[i]*a[n-i] for i in range(1,L+1)))%prime
        if not d:
            m+=1;continue
        T=C[:];factor=d*pow(b,-1,prime)%prime
        C.extend([0]*max(0,len(B)+m-len(C)))
        for i,x in enumerate(B):C[i+m]=(C[i+m]-factor*x)%prime
        if 2*L<=n:
            L=n+1-L;B=T;b=d;m=1
        else:m+=1
    return L

def integer_recurrence(a,max_order=12,surplus=3):
    a=tuple(a);n=len(a);cap=min(max_order,(n-surplus)//2)
    if cap<1 or max(abs(x).bit_length() for x in a)>512:return
    if not any(a):return Recurrence(((0,),(1,)),(0,))
    lower=modular_complexity([x%1000000007 for x in a])
    if lower>cap:return
    for d in range(max(1,lower),cap+1):
        rows=[a[i:i+d+1] for i in range(n-d)]
        z,piv=rref(rows,d)
        if len(piv)<d:
            # Higher-order hypotheses have dependent columns when a lower
            # recurrence already exists; still allow modular rank drops.
            continue
        c=tuple(z[i][-1] for i in range(d))
        if any(x.denominator!=1 for x in c):continue
        c=tuple(map(int,c))
        if any(sum(x*y for x,y in zip(c,a[i:i+d]))!=a[i+d] for i in range(n-d)):continue
        return Recurrence(tuple((-x,) for x in c)+((1,),),a[:d])

def companion(rec):
    d=rec.order
    if len(rec.polys)!=d+1 or any(len(p)!=1 for p in rec.polys) or rec.polys[-1]!=(1,):raise ValueError('monic integer constant recurrence required')
    c=tuple(-p[0] for p in rec.polys[:-1])
    if any(type(x)!=int for x in c+rec.initial):raise ValueError('integer data required')
    # Row orientation: x_{n+1}=x_n A.
    return tuple(tuple(int(i==j+1) if j<d-1 else c[i] for j in range(d)) for i in range(d))

def lift(rec):
    A=companion(rec);d=len(A);x=rec.initial
    if min(x)>=0 and all(min(row)>=0 for row in A):
        B=A;u=x;w=(1,)+(0,)*(d-1);D=tuple(tuple(int(i==j) for j in range(d)) for i in range(d))
    else:
        p=tuple(tuple(max(t,0) for t in row) for row in A)
        q=tuple(tuple(max(-t,0) for t in row) for row in A)
        B=tuple(p[i]+q[i] for i in range(d))+tuple(q[i]+p[i] for i in range(d))
        u=tuple(max(t,0) for t in x)+tuple(max(-t,0) for t in x)
        D=tuple(tuple((1 if i<d else -1)*int(i%d==j) for j in range(d)) for i in range(2*d))
        w=tuple(row[0] for row in D)
    g=graph(B,u,w)
    cert=dict(method='integer_intertwining',recurrence=[list(p) for p in rec.polys],initial=list(x),graph_dimension=len(B),projection=[list(row) for row in D],recurrence_order=d)
    return g,cert

def verify_certificate(text,cert):
    """Reconstruct actual parsed graph and check B D=D A, u D=x, w=D e0."""
    try:
        g=parse(text)
        x=tuple(cert['initial']);d=len(x)
        if not d:return False
        rec=Recurrence(tuple(tuple(p) for p in cert['recurrence']),x)
        A=companion(rec)
        states=sorted(dict(g.observations),key=lambda s:int(s[1:]))
        k=len(states);ix={s:i for i,s in enumerate(states)}
        # source renames lexically sorted B0,B1,B10,..., so rows of D
        # follow the same permutation. Recover original indices explicitly.
        orig=sorted(range(k),key=lambda i:'B'+str(i))
        raw=cert['projection']
        if len(raw)!=k or any(len(row)!=d or any(type(v)!=int for v in row) for row in raw):return False
        D=[raw[i] for i in orig]
        B=[[0]*k for _ in states];u=[0]*k;obs=dict(g.observations)
        if len(states)!=cert['graph_dimension'] or cert['recurrence_order']!=d:return False
        for s,regs,w in g.seeds:
            if regs or type(w)!=int or w<0:return False
            u[ix[s]]+=w
        for e in g.edges:
            if e.registers or e.guard!=1 or e.delay!=1 or e.bounds is not None or type(e.weight)!=int or e.weight<0:return False
            B[ix[e.source]][ix[e.target]]+=e.weight
        if any(type(obs[s])!=int or obs[s]!=D[i][0] for i,s in enumerate(states)):return False
        if any(sum(u[i]*D[i][j] for i in range(k))!=x[j] for j in range(d)):return False
        return all(sum(B[i][t]*D[t][j] for t in range(k))==sum(D[i][t]*A[t][j] for t in range(d)) for i in range(k) for j in range(d))
    except (AttributeError,KeyError,TypeError,IndexError,ValueError,ArithmeticError):return False

# One outgoing action per ordered state pair; grammar is explicit and finite.
# Choices: empty, stay, grow, reset, affine births, inclusive range,
# quadratic/conditional weights, and guarded decrease.
ACTIONS=tuple(range(13))
ACTION_NAMES=('none','stay','grow','reset','stay_affine','grow_affine','range_k','range_k1','grow_twice','grow_k','grow_parity','stay_quadratic','down')
@lru_cache(maxsize=4096)
def emit(action,k):
    if action==0:return ()
    if action==1:return ((k,1),)
    if action==2:return ((k+1,1),)
    if action==3:return ((0,1),)
    if action==4:return ((k,k+1),)
    if action==5:return ((k+1,k+1),)
    if action==6:return tuple((t,1) for t in range(k+1))
    if action==7:return tuple((t,1) for t in range(k+2))
    if action==8:return ((k+1,2),)
    if action==9:return ((k+1,k),) if k else ()
    if action==10:return ((k+1,1+k%2),)
    if action==11:return ((k,1+k*(k-1)//2),)
    if action==12:return ((k-1,1),) if k else ()
    raise ValueError('unknown action')

@dataclass(frozen=True)
class TreeSpec:
    types:int
    root:int
    actions:tuple
    def graph(self,scale=1):
        k=V(0);edges=[]
        for i,j,ac in self.actions:
            if not ac:continue
            regs=(k,);weight=1;guard=1;bounds=None
            if ac in (2,5,8,9,10):regs=(add(k,1),)
            if ac==3:regs=(0,)
            if ac in (4,5):weight=add(k,1)
            if ac in (6,7):regs=(V(1),);bounds=(0,add(k,1 if ac==6 else 2))
            if ac==8:weight=2
            if ac==9:weight=k
            if ac==10:weight=add(1,E('mod',k,2))
            if ac==11:weight=add(1,E('floor',mul(k,add(k,-1)),2))
            if ac==12:regs=(add(k,-1),);guard=E('le',1,k)
            edges.append(Edge('S'+str(i),'S'+str(j),regs,weight,guard=guard,bounds=bounds))
        return Graph(tuple(('S'+str(i),(self.root if i==0 else 0,),scale if i==0 else 0) for i in range(self.types)),tuple(edges),tuple(('S'+str(i),1) for i in range(self.types)))
    def terms(self,length,prefix=()):
        pop={(0,self.root):1};out=[]
        by=[[] for _ in range(self.types)]
        for i,j,a in self.actions:
            if a:by[i].append((j,a))
        for n in range(length):
            t=sum(pop.values())
            if t.bit_length()>4096:return None
            if n<len(prefix) and t!=prefix[n]:return None
            out.append(t)
            if n==length-1:break
            nex=defaultdict(int)
            for (i,k),w in pop.items():
                for j,a in by[i]:
                    for v,m in emit(a,k):
                        if m:nex[j,v]+=w*m
            if len(nex)>4096:return None
            pop=nex
        return tuple(out)

def specs(types,roots,slots):
    """Enumerate a user-chosen finite grammar. Slots (i,j,menu); repeated pairs allow parallel productions."""
    slots=tuple((i,j,tuple(menu)) for i,j,menu in slots)
    if types<1 or any(not 0<=i<types or not 0<=j<types or not menu or any(a not in ACTIONS for a in menu) for i,j,menu in slots):raise ValueError('invalid grammar')
    for root in roots:
        if root<0:raise ValueError('negative root')
        for choices in product(*(s[2] for s in slots)):
            yield TreeSpec(types,root,tuple((i,j,a) for (i,j,_),a in zip(slots,choices)))

def default_specs():
    # Complete enumeration of these finite menus. Cross transitions
    # structurally present, although a guard may disable them at a label.
    slots=[(i,j,ACTIONS if i==j else ACTIONS[1:]) for i in range(2) for j in range(2)]
    yield from specs(2,range(3),slots)
    # Three types arranged in a directed cycle with optional self loops.
    choices=(0,1,2,5,6,10)
    slots=[(i,j,choices if i==j else choices[1:]) for i in range(3) for j in (i,(i+1)%3)]
    yield from specs(3,range(2),slots)

@lru_cache(maxsize=1)
def tree_index():
    idx=defaultdict(list)
    for spec in default_specs():
        a=spec.terms(7)
        if a is not None:idx[a].append(spec)
    def cost(spec):
        return (sum(0 if ac==0 else 1 if ac in (1,2,3) else 2 for _,_,ac in spec.actions),spec.types,spec.root,spec.actions)
    return {k:tuple(sorted(v,key=cost)) for k,v in idx.items()}

@lru_cache(maxsize=2048)
def tree_matches(a,h=10,cap=512,max_variants=8):
    """Input normalized by root population. None limits exhaust key bucket.
    Keep one hypothesis per distinct forecast; no holdout participates.
    """
    bucket=tree_index().get(a[:7],());seen={};examined=0
    for spec in bucket:
        if cap is not None and examined>=cap:break
        if max_variants is not None and len(seen)>=max_variants:break
        examined+=1
        v=spec.terms(len(a)+h,a)
        if v is not None:seen.setdefault(v[len(a):],spec)
    return tuple(seen.items()),dict(bucket=len(bucket),examined=examined,truncated=int(examined<len(bucket)))

def exhaustive_tree(a,grammar,h=10):
    """Arbitrary finite type/slot menu, exhaustive modulo simulator limits."""
    a=tuple(a)
    for spec in grammar:
        terms=spec.terms(len(a)+h,a)
        if terms is not None:yield spec,terms[len(a):]

def search_rows(types,roots,slots,prefix,h=10,cap=2048,max_variants=8):
    """Prefix-driven exact search for arbitrary finite typed action menus.

    Assign each state's production row only when a token of that type is
    processed. Match next-generation total before descending. Enumerates every
    distinct forecast in the finite grammar if exhausted without resource
    rejection, modulo unused rules which cannot affect the requested horizon.
    """
    a=tuple(prefix);L=len(a)+h;roots=tuple(roots);slots=tuple(slots)
    if not a or a[0]!=1:return (),dict(examined=0,truncated=0,resource_rejections=0)
    if types<1 or any(root<0 for root in roots):raise ValueError('invalid types or roots')
    menus=[[] for _ in range(types)]
    for i,j,menu in slots:
        if not 0<=i<types or not 0<=j<types or not menu or any(ac not in ACTIONS for ac in menu):raise ValueError('invalid grammar')
        menus[i].append((j,tuple(menu)))
    options=[tuple(tuple(zip((j for j,_ in row),acs)) for acs in product(*(menu for _,menu in row))) for row in menus]
    if any(not row for row in options):raise ValueError('empty row domain')
    seen={};examined=0;checks=0;truncated=False;resources=0
    def stopped():
        return (cap is not None and examined>=cap) or (max_variants is not None and len(seen)>=max_variants)
    def emission_count(ac,k):
        if ac==0:return 0
        if ac in (1,2,3):return 1
        if ac in (4,5,6):return k+1
        if ac==7:return k+2
        if ac==8:return 2
        if ac==9:return k
        if ac==10:return 1+k%2
        if ac==11:return 1+k*(k-1)//2
        return int(k>=1)
    def row_total(row,labels):
        return sum(w*emission_count(ac,k) for k,w in labels for j,ac in row)
    def contribution(row,labels):
        z=Counter()
        for k,w in labels:
            for j,ac in row:
                if ac:
                    for v,m in emit(ac,k):
                        if m:z[j,v]+=w*m
        return z
    def dfs(n,pop,assigned,out):
        nonlocal examined,truncated,resources
        total=sum(pop.values())
        if n<len(a) and total!=a[n]:return
        if total.bit_length()>4096 or len(pop)>4096:
            resources+=1;return
        out=out+(total,)
        if n==L-1 or not pop:
            if not pop:
                if any(a[n+1:]):return
                out=out+(0,)*(L-len(out))
            pred=out[len(a):]
            if pred not in seen:
                actions=tuple((i,j,ac) for i in range(types) for j,ac in (assigned[i] if i in assigned else options[i][0]))
                seen[pred]=TreeSpec(types,root,actions)
            return
        labels=defaultdict(list)
        for (i,k),w in pop.items():labels[i].append((k,w))
        nex=Counter();unknown=[]
        for i,ss in labels.items():
            if i in assigned:nex.update(contribution(assigned[i],ss))
            else:unknown.append(i)
        target=a[n+1] if n+1<len(a) else None
        if target is not None and sum(nex.values())>target:return
        # Precompute exact count contributions without materializing child labels.
        # Bounds from remaining rows eliminate options before branching.
        nonlocal checks
        choices=[]
        for i in unknown:
            rr=tuple((row,row_total(row,labels[i])) for row in options[i])
            checks+=len(rr);choices.append(rr)
        lo=[0]*(len(choices)+1);hi=lo[:]
        for q in reversed(range(len(choices))):
            lo[q]=lo[q+1]+min(t for _,t in choices[q])
            hi[q]=hi[q+1]+max(t for _,t in choices[q])
        def choose(k,next_pop,chosen,count):
            nonlocal examined,truncated
            if k==len(unknown):
                if target is None or count==target:dfs(n+1,next_pop,chosen,out)
                return
            i=unknown[k]
            for row,delta_count in choices[k]:
                newcount=count+delta_count
                if target is not None and not newcount+lo[k+1]<=target<=newcount+hi[k+1]:continue
                if stopped():truncated=True;return
                examined+=1
                delta=contribution(row,labels[i])
                choose(k+1,next_pop+delta,{**chosen,i:row},newcount)
        choose(0,nex,assigned,sum(nex.values()))
    for root in roots:
        if stopped():truncated=True;break
        dfs(0,{(0,root):1},{},())
    return tuple(seen.items()),dict(examined=examined,option_checks=checks,truncated=int(truncated),resource_rejections=resources)

@lru_cache(maxsize=2048)
def cycle_matches(a,types=4,h=10,cap=2048,max_variants=8):
    # Every cross action emits at least one token at every nonnegative label.
    # Therefore this particular grammar cannot decrease in total population.
    if any(x>y for x,y in zip(a,a[1:])):return (),dict(examined=0,truncated=0,resource_rejections=0)
    menu=(0,1,2,5,6,10)
    slots=[(i,j,menu if i==j else menu[1:]) for i in range(types) for j in (i,(i+1)%types)]
    return search_rows(types,range(2),slots,a,h,cap,max_variants)
