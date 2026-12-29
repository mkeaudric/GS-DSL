"""Stage 8.6E extension, incumbent-preserving candidate union."""
import argparse,json,time
from pathlib import Path
from stage86 import run as run86,Policy,OutcomePolicy,DEFAULT_MODEL,CONFIG
from discover86e import discover
from outcome82 import candkey

def augment(a,inc,old_candidates,depth=3,width=4):
    t=time.perf_counter();cs,stats=discover(a,depth=depth,width=width)
    new=min(cs,key=candkey,default=None);union={}
    for c in list(old_candidates)+cs:
        k=tuple(c['prediction'])
        if k not in union or candkey(c)<candkey(union[k]):union[k]=c
    return dict(top=inc or new,old_top=inc,new_top=new,mdl_top=min(union.values(),key=candkey,default=None),
      candidates=cs,union=sorted(union.values(),key=candkey),stats=stats,
      extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg,depth=3,width=4):
    t=time.perf_counter();base=run86(a,prior,model,cfg);old_seconds=time.perf_counter()-t
    z=augment(a,base['top'],base['union'],depth,width)
    z.update(old_predictions=[c['prediction'] for c in base['union']],old_seconds=old_seconds,seconds=time.perf_counter()-t)
    return z

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--depth',type=int,choices=(1,2,3),default=3);p.add_argument('--width',type=int,default=4);p.add_argument('--new-only',action='store_true');p.add_argument('--save');a=p.parse_args()
    if a.new_only:z=augment(a.sequence,None,[],a.depth,a.width)
    else:z=run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config'],a.depth,a.width)
    print(json.dumps(z,indent=2))
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
