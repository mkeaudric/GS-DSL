"""Register graph IR. Integer tokens, synchronous delayed multiset rewriting.
Expressions are typed tuples, never eval'ed. Text is diagnostic, not a parser.
"""
from dataclasses import dataclass
from collections import Counter, defaultdict
from math import gcd
from gsdsl_stage7b import ArithmeticRule, arith, discover as arithmetic
from gsdsl_stage7a import PolynomialRule, roots, extend
from gsdsl_stage6 import Recurrence, Jump
from gsdsl_stage5 import Rule
from gsdsl_stage6d import Composite, forward

def E(op,*args): return (op,*args)
def V(i): return E('reg',i)
N=E('level')
def add(*a): return E('add',*a)
def mul(*a): return E('mul',*a)
def powe(a,b):return E('pow',a,b)
def evaluate(e,x,n):
    if type(e)==int:return e
    op,*a=e
    if op=='reg':return x[a[0]]
    if op=='level':return n
    if op=='arith':
        val=evaluate(a[1],x,n); b=a[2]
        if a[0] in ('digitsum','digitlen','firstdigit','reverse','mod','floor','v') and (type(b)!=int or not 2<=b<=256):raise ValueError('invalid base')
        if a[0] in ('tau','sigma','phi','mobius','prime','primepi','nthprime') and abs(val)>10000:raise ArithmeticError('number theory argument limit')
        return arith(a[0],val,b)
    v=[evaluate(t,x,n) for t in a]
    if op=='add':return sum(v)
    if op=='mul':
        from math import prod
        return prod(v)
    if op=='pow':
        if not 0<=v[1]<=64:raise ArithmeticError('exponent limit')
        return v[0]**v[1]
    if op=='mod':return v[0]%v[1]
    if op=='floor':return v[0]//v[1]
    if op=='exact':
        if not v[1] or v[0]%v[1]:raise ArithmeticError('nonexact division')
        return v[0]//v[1]
    if op=='gcd':return gcd(*v)
    if op=='eq':return int(v[0]==v[1])
    if op=='le':return int(v[0]<=v[1])
    if op=='root':
        r=roots(*v)
        if len(r)!=1:raise ArithmeticError('ambiguous root')
        return r[0]
    raise ValueError(op)

@dataclass(frozen=True)
class Edge:
    source:str
    target:str
    registers:tuple=()
    weight:object=1
    delay:int=1
    guard:object=1
    bounds:tuple|None=None # optional half-open range, binder at register index len(x)
    def __post_init__(self):
        if type(self.delay)!=int or self.delay<1:raise ValueError('positive delay required')

@dataclass(frozen=True)
class Graph:
    seeds:tuple # (state, registers, multiplicity)
    edges:tuple
    observations:tuple # (state, expression); absent state contributes zero
    def terms(self,length):
        pending=defaultdict(Counter)
        def put(n,s,x,w):
            if type(w)!=int or w<0:raise ArithmeticError('negative/noninteger population')
            if any(type(v)!=int or v.bit_length()>16384 for v in x) or w.bit_length()>16384:raise ArithmeticError('bit limit')
            if w:
                pending[n][s,x]+=w
                if pending[n][s,x].bit_length()>16384:raise ArithmeticError('population bit limit')
                if len(pending[n])>100000:raise ArithmeticError('configuration limit')
        for s,x,w in self.seeds:put(0,s,x,w)
        out=[];obs=dict(self.observations);by=defaultdict(list)
        for e in self.edges:by[e.source].append(e)
        for n in range(length):
            pop=pending.pop(n,Counter())
            if len(pop)>100000:raise ArithmeticError('configuration limit')
            out.append(sum(w*evaluate(obs.get(s,0),x,n) for (s,x),w in pop.items()))
            if out[-1].bit_length()>16384:raise ArithmeticError('observation bit limit')
            for (s,x),w in pop.items():
                for e in by[s]:
                    if n+e.delay>=length:continue
                    if e.bounds is None: envs=(x,)
                    else:
                        lo,hi=(evaluate(t,x,n) for t in e.bounds)
                        if hi-lo>100000:raise ArithmeticError('range limit')
                        envs=(x+(j,) for j in range(lo,hi))
                    for env in envs:
                        if not evaluate(e.guard,env,n):continue
                        m=evaluate(e.weight,env,n)
                        if m<0:raise ArithmeticError('negative multiplicity')
                        if m:put(n+e.delay,e.target,tuple(evaluate(t,env,n) for t in e.registers),w*m)
        return out
    def text(self):return '\n'.join([f'start {w} as {s}{x}' for s,x,w in self.seeds]+[f'at {e.source}: if {e.guard} emit {e.target}{e.registers} * {e.weight} after {e.delay}' for e in self.edges]+[f'observe {self.observations}'])

@dataclass(frozen=True)
class View:
    graph:object
    transforms:tuple=()
    stride:int=1
    def terms(self,n):
        if not n:return []
        a=self.graph.terms((n-1)*self.stride+1)[::self.stride]
        for t in reversed(self.transforms):a=forward(a,t)
        return list(a)
    def text(self):return f'view {self.transforms} stride {self.stride}\n'+self.graph.text()

def clock(expr):return Graph((('A',(),1),),(Edge('A','A'),),(('A',expr),))
def register(initial,expr):return Graph((('A',(initial,),1),),(Edge('A','A',(expr,)),),(('A',V(0)),))
def polynomial(coeff,n):return add(*(mul(c,powe(n,i)) for i,c in enumerate(coeff)))
def window(initial,expr):
    # initial terms emitted by finite warm-up chain, then sliding register window
    r=len(initial); seeds=(('W0',tuple(initial),1),); edges=[]; obs=[]
    for i in range(r):
        s=f'W{i}';obs.append((s,V(i)))
        if i<r-1:edges.append(Edge(s,f'W{i+1}',tuple(V(j) for j in range(r))))
        else:edges.append(Edge(s,s,tuple(V(j) for j in range(1,r))+(expr,)))
    return Graph(seeds,tuple(edges),tuple(obs))

def compile_rule(r):
    if isinstance(r,ArithmeticRule):
        p=r.params;x=V(0)
        if r.kind=='feature':op,b,off,a,c=p;return clock(add(mul(a,E('arith',op,add(N,off),b)),c))
        if r.kind=='floor':a,b,q=p;return clock(E('floor',add(mul(a,N),b),q))
        if r.kind=='modrec':a,b,c,m=p;expr=E('mod',add(mul(a,x,x),mul(b,x),c),m)
        elif r.kind=='gcdrec':off,a,c=p;expr=add(x,mul(a,E('gcd',add(N,off),x)),c)
        elif r.kind=='digitrec':op,b,a,c=p;expr=add(x,mul(a,E('arith',op,x,b)),c)
        else:raise ValueError(r.kind)
        return register(r.initial[0],expr)
    if isinstance(r,Recurrence):
        n=add(N,1-r.order);return window(r.initial,E('exact',mul(-1,add(*(mul(polynomial(p,n),V(i)) for i,p in enumerate(r.polys[:-1])))),polynomial(r.polys[-1],n)))
    if isinstance(r,PolynomialRule):
        n=add(N,1-r.order);cs=[]
        for j in range(3):cs.append(add(*(mul(c,*(powe(x,k) for x,k in zip((n,)+tuple(V(i) for i in range(r.order)),e[:-1]) if k)) for e,c in zip(r.powers,r.coeffs) if e[-1]==j)))
        return window(r.initial,E('root',*cs))
    if isinstance(r,Jump):return Graph(tuple((str(i),(),w) for i,w in enumerate(r.initial) if w),tuple(Edge(str(j),str(i),weight=w,delay=d) for d,M in enumerate(r.matrices,1) for i,row in enumerate(M) for j,w in enumerate(row) if w),tuple((str(i),w) for i,w in enumerate(r.observe)))
    if isinstance(r,Composite):return View(compile_rule(r.base),r.path)
    if isinstance(r,Rule):
        p=r.p;f=r.family
        if f=='matrix':
            d,flat,mu,w=p;return compile_rule(Jump((tuple(tuple(flat[j*d+i] for j in range(d)) for i in range(d)),),mu,w))
        if f=='level':a,b=p;return Graph((('A',(),1),),(Edge('A','A',weight=add(mul(a,N),b)),),(('A',1),))
        if f=='cycle':w,=p;return Graph((('0',(),1),),tuple(Edge(str(i),str((i+1)%len(w))) for i in range(len(w))),tuple((str(i),v) for i,v in enumerate(w)))
        if f=='newton':c,=p;return Graph((('0',(),1),),tuple(Edge(str(i),str(j)) for i in range(len(c)) for j in (i,i+1) if j<len(c)),tuple((str(i),v) for i,v in enumerate(c)))
        if f=='walk':h,a,b,u,d,obs=p; x=V(0);return Graph((('A',(h,),1),),(Edge('A','A',(x,),add(mul(a,x),b)),Edge('A','A',(add(x,1),),u),Edge('A','A',(add(x,-1),),d,guard=E('le',1,x))),(('A',1 if obs=='all' else E('eq',x,0)),))
        if f=='interval':
            root,lo,delta=p
            return Graph((('A',(root,),1),),(Edge('A','A',(V(1),),bounds=(lo,add(V(0),delta,1))),),(('A',1),))
        if f=='pair':
            delta,lo=p
            # E = empty, U = unbounded predecessor, B = finite predecessor.
            return Graph((('E',(),1),),(Edge('E','U',(lo,)),Edge('U','B',(V(0),lo)),Edge('U','U',(add(V(0),delta),)),Edge('B','B',(V(1),lo)),Edge('B','B',(V(0),add(V(1),delta)),guard=E('le',add(V(1),delta),V(0)))),(('E',1),('U',1),('B',1)))
        if f=='binomial':c,base=p;return View(compile_rule(base),(f'binomial:{c}',))
        if f=='macro':m,base=p;return View(compile_rule(base),stride=m)
    raise NotImplementedError(type(r).__name__+':'+getattr(r,'family',''))

def discover_conditional(prefix,h=10):
    # parity branch: affine integer or exact division. Learn branches independently.
    from gsdsl_stage7b import affine
    x=list(prefix[:-1]);y=list(prefix[1:]); choices=[]
    for parity in (0,1):
        pairs=[(u,v) for u,v in zip(x,y) if u%2==parity]
        if len(pairs)<3 or len(set(u for u,v in pairs))<2:return []
        branch=[]
        for q in range(1,9):
            ac=affine([u for u,v in pairs],[q*v for u,v in pairs])
            if ac:
                a,b=ac
                if abs(a)<=16 and abs(b)<=32 and gcd(gcd(a,b),q)==1:branch.append(E('exact',add(mul(a,V(0)),b),q))
        if not branch:return []
        choices.append(branch)
    from itertools import product
    out=[]
    for ev,od in product(*choices):
        g=Graph((('A',(prefix[0],),1),),tuple(Edge('A','A',(e,),guard=E('eq',E('mod',V(0),2),p)) for p,e in enumerate((ev,od))),(('A',V(0)),))
        try:
            a=g.terms(len(prefix)+h)
            if a[:len(prefix)]==list(prefix):out.append((g,a[len(prefix):]))
        except (ArithmeticError,ValueError):pass
    return sorted(out,key=lambda t:(len(t[0].text()),t[0].text()))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('sequence',type=int,nargs='+');p.add_argument('--conditional-only',action='store_true');a=p.parse_args();s=a.sequence
    c=discover_conditional(s) if a.conditional_only else [(compile_rule(r),list(v)) for r,v in arithmetic(s)] or discover_conditional(s)
    for g,v in c[:3]:print(g.text(),'\nnext:',v)
