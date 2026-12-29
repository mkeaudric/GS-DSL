"""Adaptive cross-lane search. All choices depend on prefix and past candidates only."""
import argparse, json, math, time
from pathlib import Path
from collections import Counter
import numpy as np
from outcome82 import (prepare,pick,action,replay,candkey,Policy,OutcomePolicy,DEFAULT_MODEL,MODEL,BUDGETS,LANES,ExactBackend,latent_candidates)

CONFIGS={
 'success':dict(alpha=0.,diversity=0.),
 'diverse':dict(alpha=0.,diversity=.65),
 'cost_diverse':dict(alpha=.25,diversity=.65),
}
CONFIG=Path(__file__).with_name('config83.json')

class Allocator:
    def __init__(self,pre,model,alpha=0.,diversity=.65,limit=22,cost_factor=1.,poly_cap=1):
        self.pre=pre;self.alpha=alpha;self.diversity=diversity;self.limit=limit;self.poly_cap=poly_cap
        self.prob,self.cost=model.actions(pre[4]);self.cost=np.maximum(self.cost,1e-5)
        self.base=pick(pre,BUDGETS,'outcome',model,**{k:model.data['selected'][k] for k in ('alpha','mix')})
        self.cap=float(sum(self.cost[3*j+l] for j,l in self.base))*cost_factor
        self.keys=[];self.acts=[];self.spent=0.;self.count=Counter();self.seen=set()
        self.tags=[]
        for j,ps in enumerate(pre[2]):
            for l in range(3):
                p=max(ps,key=lambda p:pre[3][p,LANES[l]])
                self.tags.append(set(p))
    def next(self):
        if len(self.keys)>=self.limit:return None
        # Always inspect root fast and algebra, when feasible under the predicted-cost envelope.
        for k in ((0,0),(0,1)):
            if k not in self.keys and self.spent+self.cost[3*k[0]+k[1]]<=self.cap+1e-12:return k
        best=None;bestscore=-1.
        for j in range(len(self.pre[1])):
            for l in range(3):
                k=(j,l);i=3*j+l;c=self.cost[i]
                if k in self.keys or (l==2 and self.count[l]>=self.poly_cap) or self.spent+c>self.cap+1e-12:continue
                # Discount overlap with previous actions, more strongly if they produced candidates.
                red=0.
                for ar in self.acts:
                    jj,ll=ar['j'],ar['l'];t=self.tags[i];u=self.tags[3*jj+ll]
                    sim=(len(t&u)/len(t|u)) if t|u else 1.
                    sim=max(sim,1. if j==jj else 0.)
                    sim*=1. if l==ll else .25
                    sim*=1. if ar['candidates'] else .5
                    red=max(red,sim)
                score=float(self.prob[i]/c**self.alpha)/(1+self.diversity*red)
                if score>bestscore:bestscore=score;best=k
        return best
    def add(self,ar):
        k=(ar['j'],ar['l']);assert k not in self.keys
        self.keys.append(k);self.acts.append(ar);self.spent+=float(self.cost[3*k[0]+k[1]]);self.count[k[1]]+=1
        self.seen.update(tuple(c['prediction']) for c in ar['candidates'])
    def run(self,get):
        while (k:=self.next()) is not None:self.add(get(*k))
        return self

def result(pre,acts,keys,truth=None):
    top,_,cs,seconds=replay(pre,acts,keys)
    z=dict(top=top,coverage=int(bool(cs)),calls=len(keys),seconds=seconds,lanes=[sum(l==i for j,l in keys) for i in range(3)],keys=keys,distinct=len(cs))
    if truth is not None:z.update(next1=int(top is not None and top['prediction'][0]==truth[0]),next10=int(top is not None and top['prediction']==truth),oracle=int(any(c['prediction']==truth for c in cs)))
    return z

def run(a,prior,model,cfg,cache=None,expand=False,truth=None):
    pre=prepare(tuple(a),prior);backend=ExactBackend();latent_candidates.cache_clear();cache={} if cache is None else cache
    fresh=0
    def get(j,l):
        nonlocal fresh
        if (j,l) not in cache:cache[j,l]=action(pre,j,l,10,backend);fresh+=1
        return cache[j,l]
    al=Allocator(pre,model,**cfg).run(get)
    z=result(pre,al.acts,al.keys,truth);z.update(predicted_cost=al.spent,predicted_cap=al.cap,fresh=fresh)
    if expand:
        if not al.seen:
            al.limit*=2;al.cap*=2;al.poly_cap=2;al.run(get)
        zz=result(pre,al.acts,al.keys,truth);zz.update(predicted_cost=al.spent,predicted_cap=al.cap,fresh=fresh);z['expanded']=zz
    return z

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--config',default=str(CONFIG));p.add_argument('--expand',action='store_true');p.add_argument('--save');args=p.parse_args();cfg=json.loads(Path(args.config).read_text())['config'];t=time.perf_counter();r=run(args.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),cfg,expand=args.expand);r['wall_seconds']=time.perf_counter()-t;print(json.dumps(r,indent=2));top=r.get('expanded',r)['top'];
    if top and args.save:Path(args.save).write_text(top['program'])
if __name__=='__main__':main()
