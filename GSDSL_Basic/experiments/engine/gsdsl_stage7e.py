"""7E: exact modular backend, structural description length and prefix stability.
The source grammar is unchanged. All forecasts come from 7D's verified programs.
"""
from functools import lru_cache
import os
from math import prod
from collections import Counter
import argparse,json
from gsdsl_stage7c import Graph,View
from gsdsl_stage7c2 import parse
from gsdsl_stage6e import gamma_bits
from gsdsl_stage7d import search as search7d
from exact7e import ExactBackend

# The code is a prefix-free serialization of a normalized AST, not a universal MDL.
# Integer sign mapping: 0->0, -1->1, 1->2, etc. All lists carry lengths.
OPS=('reg','level','arith','add','mul','pow','mod','floor','exact','gcd','eq','le','root')
def nat(x):return gamma_bits(x+1)
def integer(x):return nat(2*x if x>=0 else -2*x-1)
def seq_cost(xs,fn):return nat(len(xs))+sum(fn(x) for x in xs)
def text_cost(s):return seq_cost(s.encode('utf8'),lambda _:8)
@lru_cache(maxsize=0 if os.getenv('GSDSL_AST_CACHE')=='0' else 16384)
def norm(e):
    if type(e)==int:return e
    op,*a=e
    if op in ('reg','level'):return e
    if op=='arith':return (op,a[0],norm(a[1]),a[2])
    a=[norm(t) for t in a]
    if op in ('add','mul'):
        a=[y for x in a for y in (x[1:] if isinstance(x,tuple) and x[0]==op else (x,))]
        vals=[x for x in a if type(x)==int];a=[x for x in a if type(x)!=int]
        v=sum(vals) if op=='add' else prod(vals)
        if v!=(0 if op=='add' else 1) or not a:a.append(v)
        a.sort(key=repr)
        if len(a)==1:return a[0]
    # Never erase potentially undefined subexpressions (e.g. 0 * exact(1,2)).
    if op=='exact' and a[1]==1:return a[0]
    if op=='pow' and a[1]==1:return a[0]
    return (op,*a)
@lru_cache(maxsize=0 if os.getenv('GSDSL_AST_CACHE')=='0' else 16384)
def expr_cost(e):
    if type(e)==int:return 1+integer(e)
    op,*a=e;cost=1+4 # 13 op tags
    if op=='reg':return cost+nat(a[0])
    if op=='level':return cost
    if op=='arith':return cost+text_cost(a[0])+expr_cost(a[1])+integer(a[2])
    return cost+seq_cost(a,expr_cost)
def ast_key(g):
    if isinstance(g,View):return ('view',g.stride,g.transforms,ast_key(g.graph))
    names=sorted({s for s,_,_ in g.seeds}|{e.source for e in g.edges}|{e.target for e in g.edges}|{s for s,_ in g.observations});ids={s:i for i,s in enumerate(names)}
    seeds=tuple(sorted((ids[s],x,w) for s,x,w in g.seeds));edges=tuple(sorted(((ids[e.source],ids[e.target],tuple(map(norm,e.registers)),norm(e.weight),e.delay,norm(e.guard),None if e.bounds is None else tuple(map(norm,e.bounds))) for e in g.edges),key=repr));obs=tuple(sorted((ids[s],norm(v)) for s,v in g.observations))
    return ('graph',len(names),seeds,edges,obs)
def ast_cost(k):
    if k[0]=='view':return 1+nat(k[1])+seq_cost(k[2],text_cost)+ast_cost(k[3])
    _,n,seeds,edges,obs=k
    def seed(s):i,x,w=s;return nat(i)+seq_cost(x,integer)+nat(w)
    def edge(e):i,j,x,w,d,g,b=e;return nat(i)+nat(j)+seq_cost(x,expr_cost)+expr_cost(w)+nat(d)+expr_cost(g)+1+(0 if b is None else sum(map(expr_cost,b)))
    return 1+nat(n)+seq_cost(seeds,seed)+seq_cost(edges,edge)+seq_cost(obs,lambda o:nat(o[0])+expr_cost(o[1]))
@lru_cache(maxsize=16384)
def structure(program):
    k=ast_key(parse(program));return k,ast_cost(k)

def run(a,h=10,depth=2,algebra_nodes=9,poly_nodes=1,order=5,adaptive=False,validate=True,backend=None):
    a=tuple(a);backend=backend or ExactBackend()
    cs,stats=search7d(a,h,depth,algebra_nodes,poly_nodes,order,backend=backend,adaptive=adaptive)
    source_top=cs[0] if cs else None
    structural=sorted(cs,key=lambda c:(structure(c.program)[1],c.key()))
    stability=Counter();folds=[]
    # Only ambiguous predictions need extra synthesis. Fold targets are inside observed prefix.
    if validate and len({c.prediction for c in cs})>1:
        keys={structure(c.program)[0] for c in cs}
        for m in sorted({len(a)-3,len(a)-5}):
            if m<8:continue
            short,_=search7d(a[:m],len(a)-m,depth,min(algebra_nodes,3) if algebra_nodes>=0 else 3,0,order,backend=backend)
            hits={structure(c.program)[0] for c in short if c.prediction==a[m:] and structure(c.program)[0] in keys}
            stability.update(hits);folds.append((m,len(hits)))
    ranked=sorted(structural,key=lambda c:(-stability[structure(c.program)[0]],structure(c.program)[1],c.key()))
    stats.update(folds=folds,backend=dict(backend.stats),distinct_predictions=len({c.prediction for c in cs}))
    return ranked,source_top,structural[0] if structural else None,stats

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--horizon',type=int,default=10);p.add_argument('--depth',type=int,default=2);p.add_argument('--algebra-nodes',type=int,default=9);p.add_argument('--poly-nodes',type=int,default=1);p.add_argument('--adaptive',action='store_true');p.add_argument('--no-validation',action='store_true');p.add_argument('--save');a=p.parse_args();cs,_,_,s=run(a.sequence,a.horizon,a.depth,a.algebra_nodes,a.poly_nodes,adaptive=a.adaptive,validate=not a.no_validation);print(json.dumps(s,indent=2));
    for c in cs[:3]:print(structure(c.program)[1],'structural bits',c.family,c.path,'\n'+c.program,'next:',list(c.prediction))
    if a.save and cs:open(a.save,'w').write(cs[0].program)
