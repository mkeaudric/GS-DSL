"""Outcome-supervised policy for unchanged GS-DSL grammar. Targets used only in training/evaluation."""
import argparse,json,math,time,random,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from neural8 import Policy,features,TRANSFORMS
from gsdsl_stage8 import schedule,LANES,DEFAULT_MODEL
from gsdsl_stage7d import inverse_paths,latent_candidates,Candidate,DOMAIN
from gsdsl_stage7e import structure
from gsdsl_stage7c2 import parse
from gsdsl_stage6d import forward
from exact7e import ExactBackend
MODEL=Path(__file__).with_name('policy82.json'); BUDGETS=(12,9,1)

def prepare(a,prior):
    paths=list(inverse_paths(tuple(a),2));groups={}
    for p,b in paths:groups.setdefault(b,[]).append(p)
    bs=list(groups);aliases=list(groups.values());scores=prior.scores(paths)
    F=np.array([features(b) for b in bs]);rows=[]
    for j,ps in enumerate(aliases):
        for l,lane in enumerate(LANES):
            p=max(ps,key=lambda p:scores[p,lane]);sc=scores[p,lane]
            rows.append([*F[0],*F[j],len(p),len(ps),math.log(max(sc,1e-12)),*[int(t in p) for t in TRANSFORMS],*[int(l==k) for k in range(3)]])
    return paths,bs,aliases,scores,np.array(rows)

def pick(pre,budgets=BUDGETS,mode='catalog',model=None,alpha=.25,mix=.5):
    paths,bs,aliases,scores,X=pre
    if mode in ('catalog','stage8'):
        sel=schedule(paths,budgets,scores if mode=='stage8' else None)
        return [(j,l) for j,b in enumerate(bs) for l in range(3) if b in sel[LANES[l]]]
    probs,cost=model.actions(X);values=probs/np.maximum(cost,1e-5)**alpha;out=[]
    for l,budget in enumerate(budgets):
        budget=len(bs) if budget<0 else min(budget,len(bs));ncat=min(budget,math.ceil(budget*mix)) if mix else 0
        if l<2 and budget:ncat=max(1,ncat)
        if l==2 and budget==1:ncat=0
        chosen=list(range(ncat));ranked=sorted(range(len(bs)),key=lambda j:(-values[3*j+l],j));chosen=(chosen+[j for j in ranked if j not in chosen])[:budget];out.extend((j,l) for j in chosen)
    return sorted(out)

def candkey(c):return (c['bits'],c['source_bits'],c['program'],c['family'],tuple(c['path']))
def cf(c,pre,j,l):return [*pre[4][3*j+l],math.log1p(c['bits']),math.log1p(c['source_bits']),len(c['path']),*features(c['prediction'])]

def action(pre,j,l,h,backend,preserve=False):
    _,bs,aliases,_,_=pre;b=bs[j];a=bs[0];m=len(a);start=time.perf_counter();cs=latent_candidates(b,h,LANES[l],5,backend if l==1 else None);out={}
    for p in aliases[j]:
        for fam,text,expected in cs:
            try:
                v=expected
                for t in reversed(p):v=forward(v,t)
                if len(v)!=m+h or v[:m]!=a or any(x.bit_length()>16384 for x in v):continue
                program=('view stride 1\n'+''.join('transform '+t+'\n' for t in p)+text) if p else text
                if tuple(parse(program).terms(m+h))!=v:raise AssertionError('source replay mismatch')
                c=Candidate(program,v[m:],fam,p);d=dict(program=program,prediction=list(c.prediction),family=fam,path=list(p),bits=structure(program)[1],source_bits=c.bits);key=program if preserve else tuple(c.prediction)
                if key not in out or candkey(d)<candkey(out[key]):out[key]=d
            except DOMAIN:pass
    return dict(j=j,l=l,seconds=time.perf_counter()-start,candidates=sorted(out.values(),key=candkey))

def collect(a,prior,model=None,training=False,fast_only=False):
    pre=prepare(a,prior);bs=pre[1];backend=ExactBackend();latent_candidates.cache_clear();keys=set(pick(pre,(-1,0,0)))
    budgets=(12,0,0) if fast_only else BUDGETS
    keys|=set(pick(pre,budgets))|set(pick(pre,budgets,'stage8'))
    if training and not fast_only:
        r=random.Random(int(hashlib.sha256(str(a).encode()).hexdigest()[:16],16));keys.update((j,1) for j in r.sample(range(len(bs)),min(2,len(bs))));keys.add((r.randrange(len(bs)),2))
    if model is not None:
        for alpha,mix in ((0,0),(.25,0),(.25,.5),(.5,.5),(0,.5)):
            keys.update(pick(pre,budgets,'outcome',model,alpha,mix))
    return pre,[action(pre,j,l,10,backend) for j,l in sorted(keys)]

def replay(pre,acts,keys,model=None):
    selected=set(keys);got={(r['j'],r['l']) for r in acts}
    if not selected<=got:raise ValueError('missing action')
    cs={};cost=0
    for r in acts:
        j,l=r['j'],r['l']
        if (j,l) not in selected:continue
        cost+=r['seconds']
        for c in r['candidates']:
            k=tuple(c['prediction']);old=cs.get(k)
            if old is None or candkey(c)<candkey(old[0]):cs[k]=(c,j,l)
    ordered=sorted(cs.values(),key=lambda t:candkey(t[0]));top=ordered[0][0] if ordered else None;ranked=top
    if model is not None and len(ordered)>1:
        pp=model.candidates(np.array([cf(c,pre,j,l) for c,j,l in ordered]));ranked=ordered[int(np.argmax(pp))][0]
    return top,ranked,[c for c,_,_ in ordered],cost

class OutcomePolicy:
    def __init__(self,path=MODEL):
        self.data=json.loads(Path(path).read_text());self.arr={k:(np.array(d['mean']),np.array(d['scale']),[np.array(w) for w in d['weights']],[np.array(b) for b in d['bias']]) for k,d in self.data.items() if k in ('success','cost','candidate')}
    def predict(self,X,head):
        mean,scale,ws,bs=self.arr[head];v=(X-mean)/scale
        for i,(w,b) in enumerate(zip(ws,bs)):
            v=v@w+b
            if i+1<len(ws):v=np.maximum(0,v)
        v=v.ravel();return np.exp(np.clip(v,-20,10)) if head=='cost' else 1/(1+np.exp(-np.clip(v,-40,40)))
    def actions(self,X):return self.predict(X,'success'),self.predict(X,'cost')
    def candidates(self,X):return self.predict(X,'candidate')

def search(a,prior,model,budgets=BUDGETS,mode='outcome',alpha=.25,mix=.5,rerank=False):
    pre=prepare(tuple(a),prior);keys=pick(pre,budgets,mode,model,alpha,mix);latent_candidates.cache_clear();backend=ExactBackend();acts=[action(pre,j,l,10,backend) for j,l in keys];top,ranked,cs,seconds=replay(pre,acts,keys,model if rerank else None)
    return ranked if rerank else top,cs,dict(calls=dict(Counter(LANES[l] for j,l in keys)),seconds=seconds)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sequence',nargs='+',type=int);p.add_argument('--model',default=str(MODEL));p.add_argument('--mode',choices=['catalog','stage8','outcome'],default='outcome');p.add_argument('--fast-nodes',type=int,default=12);p.add_argument('--algebra-nodes',type=int,default=9);p.add_argument('--poly-nodes',type=int,default=1);p.add_argument('--alpha',type=float);p.add_argument('--mix',type=float);p.add_argument('--rerank',action='store_true');p.add_argument('--save');a=p.parse_args();model=OutcomePolicy(a.model);cfg=model.data.get('selected',{});top,cs,s=search(a.sequence,Policy(DEFAULT_MODEL),model,budgets=(a.fast_nodes,a.algebra_nodes,a.poly_nodes),mode=a.mode,alpha=a.alpha if a.alpha is not None else cfg.get('alpha',.25),mix=a.mix if a.mix is not None else cfg.get('mix',.5),rerank=a.rerank);print(json.dumps(s));print(json.dumps(top,indent=2))
    if top and a.save:Path(a.save).write_text(top['program'])
