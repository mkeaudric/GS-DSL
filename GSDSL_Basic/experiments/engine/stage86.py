"""Stage 8.6: bounded grammar-guided induction and independent candidate union."""
import argparse,json,time
from pathlib import Path
from stage85 import run as run85,Policy,OutcomePolicy,DEFAULT_MODEL,CONFIG
from discover86 import discover
from outcome82 import candkey
from version85 import invariants,violations

def augment(a,inc,old_candidates,nodes=2):
    t=time.perf_counter()
    cs,stats=discover(a,nodes=nodes)
    cnew=min(cs,key=candkey,default=None)
    union={}
    for c in list(old_candidates)+cs:
        k=tuple(c['prediction'])
        if k not in union or candkey(c)<candkey(union[k]):union[k]=c
    # Preserve an incumbent for the primary paired comparison. MDL and
    # invariant-aware ranking are exploratory ablations, not default policy.
    top=inc or cnew
    mdl=min(union.values(),key=candkey,default=None)
    return dict(top=top,old_top=inc,new_top=cnew,mdl_top=mdl,candidates=cs,
        union=list(sorted(union.values(),key=candkey)),stats=stats,extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg,nodes=2):
    t=time.perf_counter();base=run85(a,prior,model,cfg);old_seconds=time.perf_counter()-t
    cs=[g['top'] for g in base['version_space']['groups']]
    z=augment(a,base['top'],cs,nodes);z.update(old_predictions=[c['prediction'] for c in cs],old_seconds=old_seconds,seconds=time.perf_counter()-t)
    return z

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',type=int,nargs='+');p.add_argument('--nodes',type=int,default=2);p.add_argument('--new-only',action='store_true');p.add_argument('--save');a=p.parse_args()
    if a.new_only:z=augment(a.sequence,None,[],a.nodes)
    else:z=run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config'],a.nodes)
    print(json.dumps(z,indent=2))
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
