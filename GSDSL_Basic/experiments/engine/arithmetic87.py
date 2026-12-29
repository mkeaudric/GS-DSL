"""Prime-power decomposition and fixed-stride factorization graph.
No prime factoring opcode is added. Signed register observations are allowed.
Search chooses a local prime-power expression, exact multiplication checks every
observed value, and compiles a deterministic bounded trial-division machine.
"""
from collections import Counter
from math import gcd
from functools import lru_cache
from gsdsl_stage7c import Graph,Edge,View,E,V,N,add,mul,evaluate
from gsdsl_stage7e import norm,expr_cost
from gsdsl_stage7d import DOMAIN
from grammar86 import A,ordered,vector_bank,fit
from compose86e import subst
from filter87 import eq,le,all_of,any_of,neg

@lru_cache(maxsize=4096)
def factor(n):
    if n<1:raise ValueError('positive integer only')
    out=[];d=2
    while d*d<=n:
        p=1;e=0
        while n%d==0:n//=d;p*=d;e+=1
        if e:out.append((d,e,p))
        d+=1
    if n>1:out.append((n,1,n))
    return tuple(out)

def local_grammar():
    p,e,z=V(0),V(1),V(2);prev=E('exact',z,p)
    xs=[p,e,z,prev,add(p,-1),add(e,1),add(z,-1),add(z,mul(-1,prev)),add(z,prev),
        E('pow',-1,e),E('pow',p,E('mod',e,2)),E('mod',e,2),E('pow',p,2),E('pow',e,2),
        mul(e,p),mul(e,z),mul(e,prev),mul(add(e,1),z),mul(add(e,1),p),
        E('exact',add(mul(z,p),-1),add(p,-1)),
        E('exact',add(z,-1),add(p,-1)),E('pow',p,add(e,-1)),
        mul(add(p,-1),add(e,1)),
        A('phi',z),A('sigma',z),A('tau',z),A('mobius',z),A('popcount',z),
        mul(E('pow',-1,e),z),mul(eq(e,1),p),mul(eq(e,1),add(p,-1)),
        mul(eq(e,1),-1),eq(e,1),le(e,1)]
    for f in (p,e,z,prev):
        for q in (2,3,4,5):xs.extend((E('mod',f,q),E('floor',f,q)))
    return ordered(xs)

def apply(expr,p,e,z):
    # local AST (p,e,p^e), substitution may include arbitrary existing expressions.
    if type(expr)==int:return expr
    o,*a=expr
    if o=='reg':return (p,e,z)[a[0]]
    if o=='arith':return E(o,a[0],apply(a[1],p,e,z),a[2])
    return E(o,*(apply(t,p,e,z) for t in a))

def value(n,expr):
    ans=1
    for p,e,z in factor(n):ans*=evaluate(expr,(p,e,z),0)
    return ans

def factor_graph(start,expr,scale=1,stride=80):
    # H(n,a) waits until stride boundary; F(n,remaining,d,exponent,power,acc).
    # Each trial-division/advance step consumes a single level. On success
    # H holds the exact next output until sampling. If F misses the boundary
    # the graph terminates (observations zero); wrapper rejects failed scan.
    n,r,d,e,powr,acc=map(V,range(6))
    boundary=eq(E('mod',N,stride),0);act=neg(boundary)
    es=[Edge('H','H',(V(0),V(1)),guard=act),
        Edge('H','F',(add(V(0),1),add(V(0),1),2,0,1,1),guard=boundary)]
    div=eq(E('mod',r,d),0);rem1=eq(r,1);has=le(1,e);large=le(add(r,1),mul(d,d))
    # rem=1 and active pending factor or no pending factor.
    es += [Edge('F','H',(n,mul(acc,apply(expr,d,e,powr))),guard=all_of(act,rem1,has)),
           Edge('F','H',(n,acc),guard=all_of(act,rem1,neg(has))),
           Edge('F','H',(n,mul(acc,apply(expr,r,1,r))),guard=all_of(act,neg(rem1),neg(has),large)),
           Edge('F','F',(n,E('exact',r,d),d,add(e,1),mul(powr,d),acc),
             guard=all_of(act,neg(rem1),div,any_of(has,neg(large)))),
           Edge('F','F',(n,r,add(d,1),0,1,mul(acc,apply(expr,d,e,powr))),
             guard=all_of(act,neg(rem1),neg(div),has)),
           Edge('F','F',(n,r,add(d,1),0,1,acc),
             guard=all_of(act,neg(rem1),neg(div),neg(has),neg(large)))]
    return View(Graph((('H',(start,value(start,expr)),1),),tuple(es),(('H',mul(scale,V(1))),('F',0))),stride=stride)

def infer(a,stats):
    if len(a)<12 or max(abs(x).bit_length() for x in a)>128:return []
    out=[]
    for start in (1,2,3,4):
        end=start+len(a);factors=[factor(n) for n in range(start,end)]
        rows=[(fs[0],0) for fs in factors if len(fs)==1];indices=[i for i,fs in enumerate(factors) if len(fs)==1]
        others=sum(len(fs)>1 for fs in factors)
        if len(rows)<6 or others<3:continue
        scale=a[0] if start==1 else 1
        if not scale or any(x%scale for x in a):continue
        known=[a[i]//scale for i in indices]
        # Exact multiplicativity checks whenever both smaller factors visible.
        def consistent():
            for i,fs in enumerate(factors):
                if len(fs)<2:continue
                p=fs[0][2];q=(start+i)//p
                if start<=p<end and start<=q<end and a[i]*scale!=a[p-start]*a[q-start]:return False
            return True
        if not consistent():continue
        stats['multiplicative_offsets']+=1
        bank,_=vector_bank(local_grammar(),rows)
        proposed=fit(bank,known,stats,cap=12)
        # Explicit elementary local candidates as well (constant outputs and
        # observational aliases are not guaranteed equivalent).
        proposed+=list(local_grammar())
        seen=set()
        for expr in proposed:
            if expr in seen:continue
            seen.add(expr)
            try:
                if any(value(start+i,expr)*scale!=x for i,x in enumerate(a)):continue
                g=factor_graph(start,expr,scale);stats['prime_power_fits']+=1;out.append(g)
                if len(out)>=6:return out
            except DOMAIN:continue
    return out
