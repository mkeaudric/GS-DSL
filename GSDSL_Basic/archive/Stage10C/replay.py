"""Inference on the 7,008 evaluation IDs only. No 9F search is run."""
import time
from common import *
from specialist import decide,inputs
from patterns import exact
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
@lru_cache(maxsize=1)
def model():
    return read(HERE/'specialist.json')

def run_one(job):
    a,info,inc,route=job
    match=exact(a)
    p,reason,margin=decide(a,info,inc,model(),match,route)
    rec=dict(prediction=p,action=reason)
    if reason=='catalog':rec.update(rule=match[1],votes=match[2],total=match[3])
    if margin is not None:rec['margin']=round(margin,6)
    return rec

def main():
    parser=argparse.ArgumentParser(description='Replay the one-step specialist')
    for name in ['package','run','stageB']:parser.add_argument(name,type=Path)
    parser.add_argument('--out',type=Path,default=Path('out10c'))
    parser.add_argument('--workers',type=int,default=1)
    arg=parser.parse_args();arg.out.mkdir(exist_ok=True,parents=True)
    t0=time.perf_counter()
    rows,data,dev,test,B,changes=grab(arg)
    keys=[];jobs=[]
    for i in sorted(test):
        for n in (15,25):
            key=(i,n);x=rows[key];prior=B.get(key,{})
            incumbent=prior.get('forecast',changes.get(key,x['prediction']))
            route=prior.get('route',x['status'])
            a=data[i][:n]
            jobs.append((a,inputs(x),incumbent[0] if incumbent else None,route));keys.append(key)
    pool=ProcessPoolExecutor(arg.workers) if arg.workers>1 else None
    preds=pool.map(run_one,jobs,chunksize=50) if pool else map(run_one,jobs)
    with (arg.out/'predictions.tmp').open('w',encoding='utf8',newline='\n') as f:
        for j,((i,n),p) in enumerate(zip(keys,preds,strict=True),1):
            f.write(json.dumps(dict(id=i,input=n,**p),separators=(',',':'))+'\n')
            if j%3000==0:print(j,round(time.perf_counter()-t0,2),flush=True)
    if pool:pool.shutdown()
    (arg.out/'predictions.tmp').replace(arg.out/'predictions.jsonl')
    print('Done',len(jobs),round(time.perf_counter()-t0,2))
if __name__=='__main__':main()
