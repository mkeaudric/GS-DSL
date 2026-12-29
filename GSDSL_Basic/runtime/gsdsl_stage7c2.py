"""7C follow-up: executable source syntax and bounded residue guard inference.
No eval/exec: Python AST is only a tokenizer/parser for whitelisted expressions.
"""
import ast, re, argparse
from fractions import Fraction
from math import gcd
from gsdsl_stage7c import Graph, Edge, View, E, V, N, add, mul, compile_rule, discover_conditional
from gsdsl_stage6d import TRANSFORMS
IDENT=r'[A-Za-z_][A-Za-z_0-9]*'
ARITH0={'id','sqrt','square','popcount','oddpart','prime','primepi','nthprime','tau','sigma','phi','mobius'}
ARITH1={'digitsum','digitlen','firstdigit','reverse','mod','floor','v'}
FIXED={'pow':2,'mod':2,'floor':2,'exact':2,'gcd':2,'eq':2,'le':2,'root':3}

def expr(text,env):
    def cv(a):
        if isinstance(a,ast.Constant) and type(a.value)==int:
            if a.value.bit_length()>16384:raise ValueError('integer limit')
            return a.value
        if isinstance(a,ast.Name):
            if a.id=='level':return N
            if a.id in env:return V(env.index(a.id))
        if isinstance(a,ast.UnaryOp) and isinstance(a.op,ast.USub):
            v=cv(a.operand);return -v if type(v)==int else mul(-1,v)
        if isinstance(a,ast.BinOp):
            ops={ast.Add:'add',ast.Sub:'sub',ast.Mult:'mul',ast.Pow:'pow',ast.Mod:'mod',ast.FloorDiv:'floor'}
            op=ops.get(type(a.op));l,r=cv(a.left),cv(a.right)
            if op=='sub':return add(l,mul(-1,r))
            if op:return E(op,l,r)
        if isinstance(a,ast.Compare) and len(a.ops)==1:
            op={ast.Eq:'eq',ast.LtE:'le'}.get(type(a.ops[0]))
            if op:return E(op,cv(a.left),cv(a.comparators[0]))
        if isinstance(a,ast.Call) and isinstance(a.func,ast.Name) and not a.keywords:
            f=a.func.id;args=tuple(cv(x) for x in a.args)
            if f in ('add','mul'):return E(f,*args)
            if f in FIXED and len(args)==FIXED[f]:return E(f,*args)
            if f in ARITH0 and len(args)==1:return E('arith',f,args[0],0)
            if f in ARITH1 and len(args)==2 and type(args[1])==int and 2<=args[1]<=256:return E('arith',f,args[0],args[1])
        raise ValueError('unsupported expression: '+ast.dump(a))
    return cv(ast.parse(text.strip(),mode='eval').body)

def call(text):
    m=re.fullmatch(f'({IDENT})\\((.*)\\)',text.strip())
    if not m:raise ValueError('expected state(arguments): '+text)
    a=ast.parse('f('+m[2]+')',mode='eval').body
    if a.keywords:raise ValueError('no keywords')
    return m[1],tuple(ast.unparse(x) for x in a.args)

def parse(source):
    lines=[l.split('#',1)[0].strip() for l in source.splitlines()];lines=[l for l in lines if l]
    def parse_lines(lines):
        if not lines:raise ValueError('empty source')
        if lines[0].startswith('view stride '):
            stride=int(lines[0].split()[-1]);i=1;ts=[]
            if not 1<=stride<=100:raise ValueError('stride outside 1..100')
            while i<len(lines) and lines[i].startswith('transform '):
                t=lines[i][10:]
                if t not in TRANSFORMS:raise ValueError('unknown transform')
                ts.append(t);i+=1
            return View(parse_lines(lines[i:]),tuple(ts),stride)
        states={};seeds=[];edges=[];obs={}
        for l in lines:
            if l.startswith('state '):
                s,env=call(l[6:]);
                if s in states or len(set(env))!=len(env) or any(not re.fullmatch(IDENT,k) or k=='level' for k in env):raise ValueError('invalid state declaration')
                states[s]=env
        def target(s,vs,env):
            if s not in states or len(vs)!=len(states[s]):raise ValueError('state arity mismatch: '+s)
            return tuple(expr(v,env) for v in vs)
        def const(t):
            a=expr(t,());
            if type(a)!=int:raise ValueError('seed must be integer literal')
            return a
        for l in lines:
            if l.startswith('state '):continue
            if l.startswith('start '):
                w,t=l[6:].split(' as ',1);s,vs=call(t);target(s,vs,());w=const(w)
                if w<0:raise ValueError('negative seed')
                seeds.append((s,tuple(const(v) for v in vs),w))
            elif l.startswith('observe '):
                s,t=l[8:].split(':',1)
                if s not in states or s in obs:raise ValueError('bad observation')
                obs[s]=expr(t,states[s])
            elif l.startswith('at '):
                s,body=l[3:].split(':',1);env=states[s];body=body.strip();bounds=None
                if body.startswith('for '):
                    m=re.fullmatch(f'for ({IDENT}) in range\\((.*)\\): (emit .*)',body)
                    if not m or m[1] in env or m[1]=='level':raise ValueError('invalid range binder')
                    _,args=call('range('+m[2]+')')
                    if len(args)!=2:raise ValueError('range requires two bounds')
                    bounds=tuple(expr(t,env) for t in args);env=env+(m[1],);body=m[3]
                if not body.startswith('emit '):raise ValueError('expected emit')
                t,rest=body[5:].split(' weight ',1);w,rest=rest.split(' after ',1);d,g=rest.split(' when ',1);u,vs=call(t)
                edges.append(Edge(s,u,target(u,vs,env),expr(w,env),int(d),expr(g,env),bounds))
            else:raise ValueError('unknown statement: '+l)
        if not states:raise ValueError('missing state declarations')
        return Graph(tuple(seeds),tuple(edges),tuple(obs.items()))
    return parse_lines(lines)

def show_expr(e):
    if type(e)==int:return str(e)
    op,*a=e
    if op=='reg':return f'r{a[0]}'
    if op=='level':return 'level'
    if op=='arith':return a[0]+'('+show_expr(a[1])+(','+str(a[2]) if a[0] in ARITH1 else '')+')'
    return op+'('+','.join(show_expr(t) for t in a)+')'

def source(g):
    if isinstance(g,View):return f'view stride {g.stride}\n'+''.join('transform '+t+'\n' for t in g.transforms)+source(g.graph)
    arities={}
    def state(s,k):
        if s in arities and arities[s]!=k:raise ValueError('inconsistent register arity')
        arities[s]=k
    for s,x,w in g.seeds:state(s,len(x))
    for e in g.edges:state(e.target,len(e.registers))
    for s in [e.source for e in g.edges]+[s for s,_ in g.observations]:arities.setdefault(s,0)
    # Always map numeric legacy labels to valid, unambiguous identifiers.
    names={s:f'Q{i}' for i,s in enumerate(sorted(arities))}
    def node(s,x):return names[s]+'('+','.join(map(show_expr,x))+')'
    lines=['state '+node(s,tuple(V(i) for i in range(k))) for s,k in sorted(arities.items())]
    lines += [f'start {w} as {node(s,x)}' for s,x,w in g.seeds]
    for e in g.edges:
        b='' if e.bounds is None else f'for r{arities[e.source]} in range({show_expr(e.bounds[0])},{show_expr(e.bounds[1])}): '
        lines.append(f'at {names[e.source]}: {b}emit {node(e.target,e.registers)} weight {show_expr(e.weight)} after {e.delay} when {show_expr(e.guard)}')
    lines += [f'observe {names[s]}: {show_expr(v)}' for s,v in g.observations]
    return '\n'.join(lines)+'\n'

def infer_affine(pairs):
    if len(pairs)<3:return None
    x,y=pairs[0];other=next(((u,v) for u,v in pairs if u!=x),None)
    if other is None:return None
    u,v=other;a=Fraction(v-y,u-x);b=y-a*x
    from math import lcm
    q=lcm(a.denominator,b.denominator);p=int(a*q);c=int(b*q)
    if q>8 or abs(p)>16 or abs(c)>32:return None
    if not all(p*u+c==q*v for u,v in pairs):return None
    return p,c,q

def discover_residue(prefix,h=10,max_mod=5):
    """Each residue must have >=3 transitions and >=2 distinct inputs.
    Guards may depend on x or level, not on held-out data.
    """
    if len(prefix)<7:return []
    out=[];x=V(0)
    for mode,guard in [('value',x),('level',N)]:
        for m in range(2,max_mod+1):
            groups=[[] for _ in range(m)]
            for i,(u,v) in enumerate(zip(prefix,prefix[1:])):groups[(u if mode=='value' else i)%m].append((u,v))
            cs=[infer_affine(p) for p in groups]
            if any(c is None for c in cs) or len(set(cs))==1:continue
            edges=tuple(Edge('A','A',(E('exact',add(mul(p,x),b),q),),guard=E('eq',E('mod',guard,m),i)) for i,(p,b,q) in enumerate(cs))
            g=Graph((('A',(prefix[0],),1),),edges,(('A',x),))
            try:a=g.terms(len(prefix)+h)
            except (ValueError,ArithmeticError):continue
            if a[:len(prefix)]!=list(prefix):continue
            # deterministic structural cost, not tuned with holdout
            cost=5*m+sum(abs(v).bit_length()+1 for c in cs for v in c)+(mode=='level')
            out.append((g,a[len(prefix):],mode,m,cost))
    return sorted(out,key=lambda t:(t[4],t[3],t[2],source(t[0])))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sequence',nargs='*',type=int);p.add_argument('--run');p.add_argument('--terms',type=int,default=25);p.add_argument('--max-mod',type=int,default=5);a=p.parse_args()
    if a.run:
        if not 0<=a.terms<=10000:p.error('terms must be 0..10000')
        print(parse(open(a.run).read()).terms(a.terms))
    elif a.sequence:
        for g,v,mode,m,cost in discover_residue(a.sequence,max_mod=a.max_mod)[:3]:print(source(g), 'next:',v)
    else:p.print_help()
