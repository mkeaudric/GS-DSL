"""Bounded latent-register synthesis, using existing 7C.2 source grammar.
No target terms or OEIS metadata are accepted by synthesis.
"""
from collections import defaultdict,Counter
from math import gcd
from fractions import Fraction
from functools import lru_cache
from gsdsl_stage7c import Graph,Edge,E,V,N,add,mul,evaluate
from gsdsl_stage7c2 import source,parse
from gsdsl_stage7e import norm,expr_cost,structure
from gsdsl_stage7d import Candidate,DOMAIN
from gsdsl_stage6d import forward
from gsdsl_stage6e import catalog
from gsdsl_stage7d import inverse_paths
from outcome82 import candkey

X,Y=V(0),V(1)
@lru_cache(None)
def library():
    es=[X,Y,N,add(X,Y),add(X,mul(-1,Y)),mul(X,Y),mul(X,X),mul(Y,Y),mul(N,X),mul(N,Y),mul(N,N),E('gcd',X,Y),E('gcd',X,N),E('gcd',Y,N),E('gcd',X,add(N,1)),E('gcd',Y,add(N,1))]
    for t,u in ((X,Y),(Y,X)):
        es.extend([E('mod',t,u),E('floor',t,u)])
    for t in (X,Y,N):
        for q in (2,3,4,5,7,10):es.extend([E('mod',t,q),E('floor',t,q)])
    for t in (X,Y):
        es.extend(E('arith',op,t,b) for op,b in [('sqrt',0),('popcount',0),('digitsum',10),('reverse',10),('v',2)])
    return tuple(sorted(set(map(norm,es)),key=lambda e:(expr_cost(e),repr(e))))

def signature(v):
    d=tuple(x-v[0] for x in v[1:]);g=0
    for x in d:g=gcd(g,x)
    if not g:return None,0
    if next(x for x in d if x)!=abs(next(x for x in d if x)):g=-g
    return tuple(x//g for x in d),g

def affine_expr(e,p,b):
    from math import lcm
    q=lcm(p.denominator,b.denominator);a=int(p*q);c=int(b*q)
    if q>8 or abs(a)>32 or abs(c)>128:return None
    return norm(E('exact',add(mul(a,e),c),q))

def fits(rows,target,stats,pairs=True,cap=6,expand=False,alias_limit=1):
    """Enumerate one feature plus affine offset, or two features with first
    coefficient in {-2,-1,1,2}. Signatures impose all sample constraints exactly.
    CEGIS-style finite refinement: start with 4 rows, reject using remaining rows.
    """
    if len(rows)<4:return []
    if len(set(target))==1:return [target[0]] if abs(target[0])<=128 else []
    vals={}
    for e in library():
        try:
            vs=tuple(evaluate(e,(x,y),n) for x,y,n in rows)
            if max(v.bit_length() for v in vs)>8192:continue
        except DOMAIN:continue
        if vs not in vals:vals[vs]=[]
        if len(vals[vs])<alias_limit:vals[vs].append(e)
    # Keep observational aliases only by lowest cost in this bounded search;
    # they can differ later. Record as a limitation, not semantic equivalence.
    table=defaultdict(list);k=min(4,len(rows))
    for v,e in ((v,e) for v,es in vals.items() for e in es):
        sig,g=signature(v[:k]);
        if sig is not None:table[sig].append((v,e,g))
    out=set()
    def try_res(res,first=None):
        sig,g=signature(res[:k]);
        if sig is None:
            if all(t==res[0] for t in res) and abs(res[0])<=128 and first is not None:out.add(norm(add(first,res[0])))
            return
        for v,e,h in table.get(sig,()):
            p=Fraction(g,h);b=Fraction(res[0])-p*v[0]
            expr=affine_expr(e,p,b)
            if expr is None:continue
            stats['proposed']+=1
            # Counterexample from observed input only; no holdout inspection.
            if any(p*u+b!=t for u,t in zip(v,res)):
                stats['counterexamples']+=1;continue
            out.add(norm(add(first,expr)) if first is not None else expr)
    try_res(target)
    if pairs:
        for v,e in ((v,e) for v,es in vals.items() for e in es):
            if signature(v)[0] is None:continue
            for c in (-2,-1,1,2):try_res(tuple(t-c*u for t,u in zip(target,v)),norm(mul(c,e)))
    # Failure-driven expansion: allow one mandatory register term plus a two-feature update.
    # Restricted to +/-1 coefficient and triggered only if the cheaper grammar is empty.
    if expand and pairs and not out:
        stats['expanded_fits']+=1
        for anchor in (X,Y):
            av=tuple(evaluate(anchor,(x,y),n) for x,y,n in rows)
            if signature(av)[0] is None:continue
            for sign in (1,-1):
                res0=tuple(t-sign*u for t,u in zip(target,av))
                first0=norm(mul(sign,anchor))
                for v,e in ((v,e) for v,es in vals.items() for e in es):
                    if signature(v)[0] is None:continue
                    for c in (-1,1):
                        try_res(tuple(t-c*u for t,u in zip(res0,v)),norm(add(first0,mul(c,e))))
    return sorted(out,key=lambda e:(expr_cost(e),repr(e)))[:cap]

def reconstruct(a,kind):
    if kind=='lag':return tuple(zip(a,a[1:]))
    if kind=='difference':return tuple((x,y-x) for x,y in zip(a,a[1:]))
    if kind=='ratio':
        if any(x==0 or y%x for x,y in zip(a,a[1:])):return None
        return tuple((x,y//x) for x,y in zip(a,a[1:]))
    raise ValueError(kind)

def discover(a,h=10,guards=True,expand=False,preserve=False,alias_limit=1):
    a=tuple(a);m=len(a);stats=Counter();out={}
    if m<9 or max(x.bit_length() for x in a)>4096:return [],dict(stats)
    def push(g,f):
        try:
            text=source(g);v=tuple(parse(text).terms(m+h))
            if v[:m]!=a:return
            c=Candidate(text,v[m:],f,());d=dict(program=text,prediction=list(c.prediction),family=f,path=[],bits=structure(text)[1],source_bits=c.bits)
            k=text if preserve else tuple(d['prediction']);old=out.get(k)
            if old is None or candkey(d)<candkey(old):out[k]=d
        except DOMAIN:stats['domain_rejected']+=1
    for kind in ('lag','difference','ratio'):
        s=reconstruct(a,kind)
        if s is None:continue
        rows=[(*v,i) for i,v in enumerate(s[:-1])];target=tuple(v[1] for v in s[1:]);update={'lag':Y,'difference':add(X,Y),'ratio':mul(X,Y)}[kind]
        for e in fits(rows,target,stats,expand=expand,alias_limit=alias_limit):push(Graph((('A',s[0],1),),(Edge('A','A',(update,e)),),(('A',X),)), 'latent:'+kind)
        if guards:
            for mode,z in [('level',N),('value',X),('hidden',Y)]:
                for q in (2,3):
                    ids=[[] for _ in range(q)]
                    for i,(x,y,n) in enumerate(rows):ids[(n if mode=='level' else x if mode=='value' else y)%q].append(i)
                    if min(map(len,ids))<4:continue
                    es=[fits([rows[i] for i in ix],tuple(target[i] for i in ix),stats,pairs=False,cap=1,alias_limit=alias_limit) for ix in ids]
                    if any(not e for e in es) or len({e[0] for e in es})==1:continue
                    edges=tuple(Edge('A','A',(update,e[0]),guard=E('eq',E('mod',z,q),j)) for j,e in enumerate(es))
                    push(Graph((('A',s[0],1),),edges,(('A',X),)),f'latent:{kind}:{mode}{q}')
    # Phase-dependent stride recurrence: each phase separately inferred, then
    # compiled into a single r-register shift machine with current level guard.
    for r in (2,3):
        groups=[[(a[i],0,i) for i in range(j,m-r,r)] for j in range(r)]
        if min(map(len,groups))<4:continue
        es=[fits(rows,tuple(a[i+r] for x,y,i in rows),stats,pairs=expand and len(rows)>=6,cap=1,alias_limit=alias_limit) for rows in groups]
        if any(not e for e in es):continue
        # y was an artificial zero; expressions with it must be replaced by 0.
        def substitute(e):
            if e==Y:return 0
            if type(e)==int or e in (X,N):return e
            if e[0]=='arith':return E('arith',e[1],substitute(e[2]),e[3])
            return E(e[0],*(substitute(v) for v in e[1:]))
        edges=tuple(Edge('A','A',tuple(V(i) for i in range(1,r))+(substitute(e[0]),),guard=E('eq',E('mod',N,r),j)) for j,e in enumerate(es))
        push(Graph((('A',a[:r],1),),edges,(('A',X),)),f'latent:interleave{r}')
    stats['distinct']=len(out)
    return sorted(out.values(),key=candkey),dict(stats)

def composed(a,h=10,nodes=4,expand=True,preserve=False,alias_limit=1):
    a=tuple(a);m=len(a);out={};stats=Counter();groups={}
    for p,b in inverse_paths(a,1):groups.setdefault(b,[]).append(p)
    # Root and short inverse paths, prioritize lower magnitude on remaining paths.
    bs=list(groups);bs[1:]=sorted(bs[1:],key=lambda b:(sum(x.bit_length() for x in b),groups[b][0]))
    for b in bs[:nodes]:
        cs,s=discover(b,h,preserve=preserve,alias_limit=alias_limit);stats.update(s);stats['latent_calls']+=1
        if expand and not cs:
            cs,s=discover(b,h,expand=True,preserve=preserve,alias_limit=alias_limit);stats.update(s);stats['expanded_nodes']+=1
        for p in groups[b]:
            for c in cs:
                try:
                    v=b+tuple(c['prediction'])
                    for t in reversed(p):v=forward(v,t)
                    if v[:m]!=a or len(v)!=m+h:continue
                    text=('view stride 1\n'+''.join('transform '+t+'\n' for t in p)+c['program']) if p else c['program']
                    if tuple(parse(text).terms(m+h))!=v:continue
                    cc=Candidate(text,v[m:],c['family'],p);d=dict(program=text,prediction=list(cc.prediction),family=cc.family,path=list(p),bits=structure(text)[1],source_bits=cc.bits);k=text if preserve else tuple(d['prediction']);old=out.get(k)
                    if old is None or candkey(d)<candkey(old):out[k]=d
                except DOMAIN:pass
    return sorted(out.values(),key=candkey),dict(stats)
