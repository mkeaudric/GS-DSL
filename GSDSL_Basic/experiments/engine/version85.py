"""Finite semantic version spaces; exact polynomial certificates for a restricted IR.
All input is an observed prefix plus executable candidate programs, never ground truth.
"""
from collections import defaultdict
from math import gcd
from gsdsl_stage7c import Graph, View, Edge, N
from functools import lru_cache
from gsdsl_stage7c2 import parse
from gsdsl_stage7d import DOMAIN
from outcome82 import candkey

def _add(p,q):
    a=[0]*max(len(p),len(q))
    for i,v in enumerate(p):a[i]+=v
    for i,v in enumerate(q):a[i]+=v
    while len(a)>1 and a[-1]==0:a.pop()
    return tuple(a)

def _mul(p,q):
    if len(p)+len(q)>66:raise ValueError('polynomial degree bound')
    a=[0]*(len(p)+len(q)-1)
    for i,v in enumerate(p):
        for j,w in enumerate(q):a[i+j]+=v*w
    return _add(a,(0,))

def polynomial(e):
    if type(e)==int:return (e,)
    if e==N:return (0,1)
    op,*args=e
    if op in ('add','mul'):
        p=(0,) if op=='add' else (1,)
        for a in args:p=(_add if op=='add' else _mul)(p,polynomial(a))
        return p
    if op=='pow' and type(args[1])==int and 0<=args[1]<=16:
        q=polynomial(args[0]);p=(1,)
        for _ in range(args[1]):p=_mul(p,q)
        return p
    raise ValueError('not in certified polynomial subset')

def linear_dim(g):
    """Dimension bound for exact register-free linear graphs and selected views."""
    if isinstance(g,View):
        d=linear_dim(g.graph)
        if d is None or g.stride>4:return None
        for t in reversed(g.transforms):
            if t in ('sum','difference'):d+=1
            elif not t.startswith('binomial:'):return None
        return d
    if not isinstance(g,Graph):return None
    if any(x or type(w)!=int for _,x,w in g.seeds):return None
    if any(e.registers or e.bounds is not None or e.guard!=1 or type(e.weight)!=int or e.weight<0 for e in g.edges):return None
    if any(type(o)!=int for _,o in g.observations):return None
    names={s for s,_,_ in g.seeds}|{e.source for e in g.edges}|{e.target for e in g.edges}|{s for s,_ in g.observations}
    return max(1,len(names)*max((e.delay for e in g.edges),default=1))

@lru_cache(maxsize=8192)
def proof_key(g):
    # Exactly one always-live, register-free clock. No transforms or partial operators.
    if isinstance(g,Graph) and len(g.seeds)==len(g.edges)==len(g.observations)==1:
        s,x,w=g.seeds[0];o,e=g.observations[0]
        if x==() and w==1 and o==s and g.edges[0]==Edge(s,s):
            try:return ('polynomial',polynomial(e))
            except ValueError:pass
    # For two linear realizations of dimension <=16, equality of the first 32
    # outputs proves equality for all indices by Cayley-Hamilton on their
    # direct-sum difference realization (dimension <=32).
    d=linear_dim(g)
    if d is not None and d<=16:
        try:return ('linear32',tuple(g.terms(32)))
        except DOMAIN:pass
    # Identical parsed IR is a structural identity, not a general equivalence solver.
    return ('ir',g)

def invariants(a):
    """Conjectures from observed data only, never hard semantic constraints."""
    out=[]
    if min(a)>=0:out.append(('nonnegative',0))
    elif max(a)<=0:out.append(('nonpositive',0))
    ds=[y-x for x,y in zip(a,a[1:])]
    if ds and min(ds)>=0 and max(ds)>0:out.append(('nondecreasing',0))
    elif ds and max(ds)<=0 and min(ds)<0:out.append(('nonincreasing',0))
    g=0
    for v in ds:g=gcd(g,v)
    if 2<=g<=1024:out.append(('residue',(g,a[0]%g)))
    return out

def violations(a,p,inv):
    seq=(a[-1],)+tuple(p);bad=[]
    for k,v in inv:
        if k=='nonnegative':fail=min(p)<0
        elif k=='nonpositive':fail=max(p)>0
        elif k=='nondecreasing':fail=any(x>y for x,y in zip(seq,seq[1:]))
        elif k=='nonincreasing':fail=any(x<y for x,y in zip(seq,seq[1:]))
        elif k=='residue':fail=any(x%v[0]!=v[1] for x in p)
        else:raise ValueError(k)
        if fail:bad.append(k)
    return bad

def space(a,cs,support=None,h=10,audit=20,audit_cap=24):
    if h<1 or audit<h or audit_cap<0:raise ValueError("invalid horizon or audit budget")
    a=tuple(a);support=support or {};groups=defaultdict(list);rejects=0
    # Revalidate exact prefix and advertised forecast; do not trust candidate metadata.
    unique={}
    for c in cs:
        k=c['program']
        if k not in unique or candkey(c)<candkey(unique[k]):unique[k]=c
    for c in sorted(unique.values(),key=candkey):
        try:
            g=parse(c['program']);v=tuple(g.terms(len(a)+h))
            if v[:len(a)]!=a or v[len(a):]!=tuple(c['prediction']):raise ValueError('mismatch')
            groups[tuple(c['prediction'])].append((c,g))
        except DOMAIN:rejects+=1
    inv=invariants(a);rows=[];budget=audit_cap;queues=[];exts=[]
    for pred,items in sorted(groups.items(),key=lambda kv:candkey(kv[1][0][0])):
        pk=defaultdict(list)
        for c,g in items:pk[proof_key(g)].append((c,g))
        queues.append(list(pk.values()));exts.append(set())
        rows.append(dict(prediction=list(pred),top=items[0][0],programs=len(items),
            certified_classes=len(pk),polynomial_classes=sum(k[0]=='polynomial' for k in pk),
            linear_classes=sum(k[0]=='linear32' for k in pk),
            extended_groups=0,audit_unknown=len(pk),audit_failed=0,audit_skipped=len(pk),
            extension_divergence=False,folds=sorted(support.get(pred,set())),
            violations=violations(a,pred,inv)))
    # Round-robin over forecasts so a large alias group cannot monopolize the audit.
    for j in range(max(map(len,queues),default=0)):
        if not budget:break
        for i,q in enumerate(queues):
            if not budget:break
            if j>=len(q):continue
            budget-=1;r=rows[i];r['audit_skipped']-=1
            try:
                v=tuple(q[j][0][1].terms(len(a)+audit))
                if v[:len(a)+h]!=a+tuple(r['prediction']):raise ValueError('non-prefix-consistent extension')
                exts[i].add(v[len(a):]);r['audit_unknown']-=1
            except DOMAIN:r['audit_failed']+=1
    for r,ext in zip(rows,exts):
        r['extended_groups']=len(ext);r['extension_divergence']=len(ext)>1
    return dict(groups=rows,invalid=rejects,unique_programs=sum(r['programs'] for r in rows),
        conjectured_invariants=inv,audit_horizon=audit,audited_classes=audit_cap-budget,
        divergent_groups=sum(r['extension_divergence'] for r in rows))

def choose(vs,incumbent=None,margin=16):
    rows=vs['groups']
    if not rows:return dict(top=None,competitive=0,consensus=[],strict_next1=None,strict_next10=None,reason='empty')
    def rank(r):return (-len(r['folds']),len(r['violations']),candkey(r['top']))
    best=min(rows,key=rank)
    old=next((r for r in rows if incumbent and r['prediction']==incumbent['prediction']),None)
    # Stability must positively support changes to an existing forecast. Invariants alone are soft.
    chosen=best;reason='no_incumbent' if old is None else 'stable_switch'
    if old is not None:
        stronger=len(best['folds'])>len(old['folds']) and len(best['violations'])<=len(old['violations'])
        # Post-pilot rule: an alternative supported by both observed folds may
        # replace the incumbent when it is BOTH simpler and violates fewer
        # conjectures. Never use mere invariant agreement or multiplicity alone.
        dominates=(len(best['folds'])==len(old['folds'])>=2
            and set(best['violations'])<set(old['violations'])
            and best['top']['bits']<old['top']['bits'])
        if not (stronger or dominates):
            chosen=old;reason='retain_incumbent'
        elif dominates:reason='supported_invariant_mdl_switch'
    # A set of competitive forecast groups, not probability or multiplicity-weighted voting.
    # Always include selected forecast (even if the soft-evidence heuristic ranked it lower).
    minbits=min(r['top']['bits'] for r in rows)
    plausible=[r for r in rows if r is chosen or r['top']['bits']<=minbits+margin
        or (r['folds'] and len(r['folds'])>=len(chosen['folds']))]
    common=[]
    for values in zip(*(r['prediction'] for r in plausible)):
        if len(set(values))!=1:break
        common.append(values[0])
    return dict(top=chosen['top'],competitive=len(plausible),consensus=common,
        strict_next1=common[0] if common else None,strict_next10=common if len(common)==10 else None,
        reason=reason)
