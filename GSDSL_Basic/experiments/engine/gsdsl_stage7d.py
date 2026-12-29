"""7D: canonical inverse search with a common executable register-graph IR.
Budgets are explicit; MDL is a self-delimiting UTF-8 source code, not a universal optimum.
No OEIS ID or target term is used by search. All retained programs replay from source.
"""
from dataclasses import dataclass
from collections import Counter
from functools import lru_cache
import argparse,json
from gsdsl_stage6d import inverse,forward
from gsdsl_stage6e import catalog,gamma_bits
from gsdsl_stage6 import infer_recurrences,infer_jump
from benchmark_tm import direct_cached,static_index
from gsdsl_stage7a import discover as polynomial
from gsdsl_stage7b import discover as arithmetic
from gsdsl_stage7c import View,compile_rule,discover_conditional
from gsdsl_stage7c2 import source,parse,discover_residue

DOMAIN=(ArithmeticError,ValueError,OverflowError)
@dataclass(frozen=True)
class Candidate:
    program:str
    prediction:tuple
    family:str
    path:tuple
    @property
    def bits(self):
        b=len(self.program.encode('utf8'))
        return gamma_bits(b+1)+8*b
    def key(self):return self.bits,self.program,self.family,self.path

def inverse_paths(a,depth,quotient=True):
    a=tuple(a); cache={():a}
    def get(p):
        if p not in cache:
            prev=get(p[:-1]);v=None
            if prev is not None:
                try:
                    b=inverse(prev,p[-1]);
                    if forward(b,p[-1])==prev and all(x.bit_length()<=16384 for x in b):v=b
                except DOMAIN:pass
            cache[p]=v
        return cache[p]
    for p in ((),)+catalog(depth,quotient).paths:
        b=get(p)
        if b is not None:yield p,b

@lru_cache(maxsize=256)
def latent_candidates(b,h,lane,order,backend=None):
    m=len(b);out=[]
    def push(f,r,p=None,compiled=False):
        try:
            g=r if compiled else compile_rule(r)
            expected=tuple(r.terms(m+h)) if p is None else b+tuple(p)
            if len(expected)!=m+h or expected[:m]!=b:return
            text=source(g)
            # Check actual interpreter and serialization against original implementation.
            if tuple(parse(text).terms(m+h))!=expected:raise AssertionError('compiler mismatch '+text)
            out.append((f,text,expected))
        except DOMAIN:pass
    if lane=='fast':
        for r,p in arithmetic(b,h):push('arithmetic:'+r.kind,r,p)
        for g,p in discover_conditional(b,h):push('conditional:parity',g,p,True)
        for g,p,mode,mod,cost in discover_residue(b,h):push('conditional:'+mode,g,p,True)
    elif lane=='algebra':
        if min(b)>=0:
            for r in sorted(direct_cached(list(b))|set(static_index(m)[1].get(b,())),key=lambda r:r.text()):push('graph:'+r.family,r)
        rr=infer_recurrences(b) if backend is None else infer_recurrences(b,solver=backend.solve,ranker=backend.rank)
        for r in rr:push('algebra:'+r.family,r)
        for r in infer_jump(b,rr):push('jump',r)
    elif lane=='polynomial':
        for r in polynomial(b,max_order=order)[0]:push('polynomial',r)
    else:raise ValueError(lane)
    return tuple(out)

def search(a,h=10,depth=2,algebra_nodes=9,poly_nodes=1,order=5,quotient=True,fast_only=False,backend=None,adaptive=False):
    """Root counts toward budgets; -1 means all distinct valid latent prefixes.
    Algebra and polynomial budgets use breadth-first catalog order. Fast lane
    runs at every valid path. No pruning based on observed holdout performance.
    """
    a=tuple(a);m=len(a)
    if m<6 or h<1 or any(type(x)!=int for x in a):raise ValueError('need >=6 integer terms and positive horizon')
    if any(x.bit_length()>16384 for x in a):return [],{'oversize':True}
    paths=list(inverse_paths(a,depth,quotient));stats=Counter();
    if adaptive:
        # Root first; then prefer small latent magnitudes at equal depth.
        paths.sort(key=lambda pb:(len(pb[0]),sum(abs(x).bit_length() for x in pb[1]),pb[0]))
    out={};local={};visited={k:set() for k in ('fast','algebra','polynomial')}
    stats.update(valid_paths=len(paths),catalog_paths=1+len(catalog(depth,quotient).paths))
    for path,b in paths:
        for lane,budget in [('fast',-1),('algebra',0 if fast_only else algebra_nodes),('polynomial',0 if fast_only else poly_nodes)]:
            key=(b,lane)
            if key not in local:
                if budget>=0 and len(visited[lane])>=budget:stats[lane+'_skipped_paths']+=1;continue
                visited[lane].add(b);local[key]=latent_candidates(b,h,lane,order,backend if lane=='algebra' else None);stats[lane+'_calls']+=1
            else:stats['cache_hits']+=1
            for fam,text,expected in local[key]:
                # Compose over the compiled graph, not the legacy rule text.
                try:
                    vals=expected
                    for t in reversed(path):vals=forward(vals,t)
                    if vals[:m]!=a or len(vals)!=m+h or any(x.bit_length()>16384 for x in vals):continue
                    final=('view stride 1\n'+''.join('transform '+t+'\n' for t in path)+text) if path else text
                    if final in out:continue
                    if tuple(parse(final).terms(m+h))!=vals:raise AssertionError('composite compiler mismatch')
                    out[final]=Candidate(final,vals[m:],fam,path)
                except DOMAIN:stats['domain_rejected_candidates']+=1
    stats['candidates']=len(out)
    stats['budget_limited']=bool(stats['algebra_skipped_paths'] or stats['polynomial_skipped_paths'])
    return sorted(out.values(),key=Candidate.key),dict(stats)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--horizon',type=int,default=10);p.add_argument('--depth',type=int,default=2);p.add_argument('--algebra-nodes',type=int,default=9);p.add_argument('--poly-nodes',type=int,default=1);p.add_argument('--order',type=int,default=5);p.add_argument('--fast-only',action='store_true');p.add_argument('--top',type=int,default=3);p.add_argument('--save');a=p.parse_args()
    c,s=search(a.sequence,a.horizon,a.depth,a.algebra_nodes,a.poly_nodes,a.order,fast_only=a.fast_only);print(json.dumps(s,indent=2))
    for r in c[:a.top]:print(r.bits,'bits',r.family,r.path,'\n'+r.program+'next:',list(r.prediction))
    if a.save and c:open(a.save,'w').write(c[0].program)
