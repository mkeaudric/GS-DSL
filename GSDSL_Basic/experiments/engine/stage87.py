"""Stage 8.7: counterexample-guided and typed arithmetic/compositional synthesis."""
import argparse,json,time
from pathlib import Path
from dataclasses import replace
from collections import Counter
from gsdsl_stage7c import Graph,View
from gsdsl_stage7c2 import source,parse
from gsdsl_stage7d import Candidate,DOMAIN
from gsdsl_stage7e import structure
from outcome82 import candkey
from stage86e import run as run86e,Policy,OutcomePolicy,DEFAULT_MODEL,CONFIG
import filter87,arithmetic87,triangle87,cegis87,recursive87

def shape(a):
    return dict(monotone=all(x<y for x,y in zip(a,a[1:])),alphabet=len(set(a)),
        nonnegative=min(a)>=0,max_bits=max(x.bit_length() for x in a),
        span=max(a)-min(a),zero_count=a.count(0),initial_zeros=next((i for i,x in enumerate(a) if x),len(a)))

def allocation(a,inc,policy='adaptive'):
    """Prefix-only, outcome-aware (incumbent existence, never correctness).
    Cheap narrow arithmetic lanes on all, intensive lanes for no-incumbent or
    problem-shape opportunity. Fixed bounds for reproducibility."""
    s=shape(a);hard=inc is None
    lanes=['multiplicative','triangle']
    if policy=='all' or hard or s['alphabet']==2:lanes+=['binary']
    if policy=='all' or hard or (s['monotone'] and max(y-x for x,y in zip(a,a[1:]))>48):lanes+=['filter']
    if policy=='all' or hard:lanes+=['conditional','recursive','transient']
    return lanes,(24 if hard or policy=='all' else 8),(64 if hard or policy=='all' else 48)

def completed(g,n):
    """Separate token-liveness certificate for fixed-stride search machines.
    An exhausted scan/factorization is not a numeric zero prediction."""
    if not isinstance(g,View):return True
    return View(replace(g.graph,observations=(('H',1),)),stride=g.stride).terms(n)==[1]*n

def discover(a,h=10,inc=None,policy='adaptive',lanes=None):
    a=tuple(a);m=len(a);stats=Counter();out={};timing={}
    if m<10 or max(x.bit_length() for x in a)>1024:return [],dict(stats),timing,[]
    use,budget,beam=allocation(a,inc,policy)
    if lanes is not None:use=lanes
    def push(g,f,tree=None):
        try:
            if f in ('scan_filter','multiplicative') and not completed(g,m+h):stats['bounded_exhausted']+=1;return
            text=source(g);v=tuple(parse(text).terms(m+h))
            if len(v)!=m+h or v[:m]!=a or max(x.bit_length() for x in v)>16384:stats['execution_rejected']+=1;return
            if f in ('scan_filter','periodic_filter') and not all(x<y for x,y in zip(v,v[1:])):stats['bounded_exhausted']+=1;return
            p=g.transforms if isinstance(g,View) else ()
            c=Candidate(text,v[m:],f,p)
            row=dict(program=text,prediction=list(v[m:]),family='87:'+f,path=list(p),bits=structure(text)[1],source_bits=c.bits)
            if tree:row['tree_nodes']=tree.nodes;row['tree_depth']=tree.depth
            old=out.get(tuple(v[m:]))
            if old is None or candkey(row)<candkey(old):out[tuple(v[m:])]=row
            stats['verified_programs']+=1;stats['verified_'+f]+=1
        except DOMAIN:stats['domain_rejected']+=1
    for lane in use:
        t=time.perf_counter()
        if lane=='multiplicative':
            for g in arithmetic87.infer(a,stats):push(g,lane)
        elif lane=='triangle':
            for g in triangle87.infer(a,stats):push(g,lane)
        elif lane=='binary' and len(set(a))==2:
            for g in cegis87.binary_clock(a,stats,beam):push(g,lane)
        elif lane=='filter':
            for g,f in filter87.infer(a,stats,beam):push(g,f)
        elif lane=='conditional':
            for g in cegis87.infer(a,stats):push(g,lane)
        elif lane=='recursive':
            for node in recursive87.Search(stats,budget).solve(a,2,root=True):push(node.graph,node.op,node)
        elif lane=='transient':
            for g,f in recursive87.transient(a,stats):push(g,f)
        timing[lane]=time.perf_counter()-t
        stats['lane_'+lane]+=1
    return sorted(out.values(),key=candkey),dict(stats),timing,use

def augment(a,inc,old_candidates,policy='adaptive'):
    t=time.perf_counter();cs,stats,times,lanes=discover(a,inc=inc,policy=policy)
    union={}
    for c in list(old_candidates)+cs:
        k=tuple(c['prediction'])
        if k not in union or candkey(c)<candkey(union[k]):union[k]=c
    top=min(cs,key=candkey,default=None)
    return dict(top=inc or top,old_top=inc,new_top=top,mdl_top=min(union.values(),key=candkey,default=None),union=sorted(union.values(),key=candkey),candidates=cs,stats=stats,lane_seconds=times,lanes=lanes,shape=shape(tuple(a)),extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg,policy='adaptive'):
    t=time.perf_counter();base=run86e(a,prior,model,cfg);old_seconds=time.perf_counter()-t
    z=augment(a,base['top'],base['union'],policy)
    z.update(old_predictions=[c['prediction'] for c in base['union']],old_seconds=old_seconds,seconds=time.perf_counter()-t)
    return z

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--policy',choices=('adaptive','all'),default='adaptive');p.add_argument('--new-only',action='store_true');p.add_argument('--save');a=p.parse_args()
    z=augment(a.sequence,None,[],a.policy) if a.new_only else run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config'],a.policy)
    print(json.dumps(z,indent=2))
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
