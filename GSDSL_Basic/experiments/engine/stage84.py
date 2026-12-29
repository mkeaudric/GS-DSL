"""Stage 8.4: reserve fast exploration and expand bounded latent-register search."""
import argparse,json,time
from pathlib import Path
from allocation83 import Allocator,run as run83,result,CONFIG
from outcome82 import prepare,pick,action,Policy,OutcomePolicy,DEFAULT_MODEL,ExactBackend,latent_candidates,candkey
from latent84 import composed

class ReservedAllocator(Allocator):
    def __init__(self,*a,min_fast=3,**kw):
        super().__init__(*a,**kw);self.min_fast=min_fast
        self.fastkeys=[k for k in self.base if k[1]==0]
        # Pick the top scoring non-root fast actions, not catalog order.
        self.fastkeys.sort(key=lambda k:(k!=(0,0),-self.prob[3*k[0]]))
    def next(self):
        if len(self.keys)>=self.limit:return None
        if self.count[0]<self.min_fast:
            for k in self.fastkeys:
                if k not in self.keys and self.spent+self.cost[3*k[0]]<=self.cap+1e-12:return k
        return super().next()

def augment(a,incumbent=None,nodes=4,h=10):
    cs,stats=composed(a,h,nodes)
    # Preserve established predictions; alternate MDL policy for ablation only.
    new=cs[0] if cs else None
    ranked=min(([incumbent] if incumbent else [])+cs,key=candkey,default=None)
    return dict(top=incumbent or new,latent_top=new,mdl_top=ranked,candidates=cs,stats=stats)

def run(a,prior,model,cfg,nodes=4,reserve=3,always=False):
    pre=prepare(tuple(a),prior);backend=ExactBackend();latent_candidates.cache_clear()
    al=ReservedAllocator(pre,model,min_fast=reserve,**cfg).run(lambda j,l:action(pre,j,l,10,backend))
    base=result(pre,al.acts,al.keys);base['predicted_cost']=al.spent;base['predicted_cap']=al.cap
    t=time.perf_counter();z=augment(a,base['top'],nodes) if always or not base['top'] else dict(top=base['top'],latent_top=None,mdl_top=base['top'],candidates=[],stats={})
    z['latent_seconds']=time.perf_counter()-t;z['base']=base
    return z

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--nodes',type=int,default=4);p.add_argument('--reserve',type=int,default=3);p.add_argument('--latent-only',action='store_true');p.add_argument('--always',action='store_true');p.add_argument('--save');a=p.parse_args()
    if a.latent_only:z=augment(a.sequence,nodes=a.nodes)
    else:z=run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config'],a.nodes,a.reserve,a.always)
    print(json.dumps(z,indent=2));
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
