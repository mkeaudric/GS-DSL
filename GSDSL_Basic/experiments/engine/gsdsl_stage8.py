"""Neural-guided exact synthesis using the unchanged GS-DSL 7C.2 grammar."""
import argparse,json,math
from collections import Counter
from pathlib import Path
from neural8 import Policy
from gsdsl_stage7d import inverse_paths,latent_candidates,Candidate,DOMAIN
from gsdsl_stage6d import forward
from gsdsl_stage7c2 import parse
from gsdsl_stage7e import structure
from exact7e import ExactBackend

DEFAULT_MODEL=Path(__file__).with_name('policy8.json')
LANES=('fast','algebra','polynomial')

def schedule(paths,budgets,scores=None):
    """Choose distinct latent prefixes per lane; all equivalent-prefix paths may reuse results.
    Root is mandatory in fast and algebra lanes when budget permits, but polynomial lane
    can spend its sole call elsewhere. No budget is enlarged by guidance.
    """
    out={}
    for lane,budget in zip(LANES,budgets):
        if budget<0:out[lane]={b for _,b in paths};continue
        ranked=paths if scores is None else sorted(paths,key=lambda pb:(-scores[pb[0],lane],len(pb[0]),pb[0]))
        if scores is not None and lane!='polynomial':ranked=[paths[0]]+ranked
        unique=list(dict.fromkeys(b for _,b in ranked));out[lane]=set(unique[:budget])
    return out

def search(a,h=10,depth=2,fast_nodes=-1,algebra_nodes=9,poly_nodes=1,order=5,policy=None,neural_rank=False):
    a=tuple(a);m=len(a)
    if m<6 or h<1 or any(type(x)!=int for x in a):raise ValueError('need >=6 integer terms and positive horizon')
    if any(x.bit_length()>16384 for x in a):return [],[],{'oversize':True}
    paths=list(inverse_paths(a,depth));scores=policy.scores(paths) if policy is not None else None
    chosen=schedule(paths,(fast_nodes,algebra_nodes,poly_nodes),scores)
    backend=ExactBackend();local={};out={};stats=Counter(valid_paths=len(paths))
    for path,b in paths:
        for lane in LANES:
            if b not in chosen[lane]:continue
            key=b,lane
            if key not in local:
                local[key]=latent_candidates(b,h,lane,order,backend if lane=='algebra' else None);stats[lane+'_calls']+=1
            for family,text,expected in local[key]:
                try:
                    v=expected
                    for t in reversed(path):v=forward(v,t)
                    if len(v)!=m+h or v[:m]!=a or any(x.bit_length()>16384 for x in v):continue
                    program=('view stride 1\n'+''.join('transform '+t+'\n' for t in path)+text) if path else text
                    if program in out:continue
                    if tuple(parse(program).terms(m+h))!=v:raise AssertionError('composite compiler mismatch')
                    out[program]=Candidate(program,v[m:],family,path)
                except DOMAIN:stats['domain_rejected']+=1
    structural=sorted(out.values(),key=lambda c:(structure(c.program)[1],c.key()))
    def key(c):
        lane='polynomial' if c.family=='polynomial' else 'fast' if c.family.startswith(('arithmetic:','conditional:')) else 'algebra'
        # Heuristic prior penalty, not a calibrated probability or learned candidate scorer.
        p=scores[c.path,lane] if scores is not None else 1.
        return (structure(c.program)[1]-8*math.log2(max(1e-12,p)),structure(c.program)[1],c.key())
    ranked=sorted(structural,key=key) if neural_rank and scores is not None else structural
    stats.update(candidates=len(out),distinct_predictions=len({c.prediction for c in structural}))
    return ranked,structural,dict(stats)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--model',default=str(DEFAULT_MODEL));p.add_argument('--depth',type=int,choices=[0,1,2],default=2);p.add_argument('--horizon',type=int,default=10);p.add_argument('--fast-nodes',type=int,default=-1);p.add_argument('--algebra-nodes',type=int,default=9);p.add_argument('--poly-nodes',type=int,default=1);p.add_argument('--unguided',action='store_true');p.add_argument('--neural-rank',action='store_true');p.add_argument('--save');a=p.parse_args();cs,_,s=search(a.sequence,a.horizon,a.depth,a.fast_nodes,a.algebra_nodes,a.poly_nodes,policy=None if a.unguided else Policy(a.model),neural_rank=a.neural_rank);print(json.dumps(s,indent=2))
    for c in cs[:3]:print(c.family,c.path,structure(c.program)[1],'bits\n'+c.program+'next:',list(c.prediction))
    if a.save and cs:Path(a.save).write_text(cs[0].program)
