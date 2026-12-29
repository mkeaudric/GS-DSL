"""Generate 10B forecasts from prefixes alone. No ground truth is passed to workers."""
import argparse,json,time
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from corpus import HERE,read,load,check
from structure import structural
from numeric import numeric

@lru_cache(maxsize=1)
def model():return read(HERE/'numeric_model.json')
def predict(prefix):
    hit=structural(prefix)
    if hit:rule,p=hit;return dict(route='structure',rule=rule,forecast=p)
    p,confidence=numeric(prefix,model())
    return dict(route='numeric',first_score=confidence,forecast=p)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('pkg',type=Path);ap.add_argument('run',type=Path)
    ap.add_argument('--out',type=Path,default=Path('replay'))
    ap.add_argument('--workers',type=int,default=1)
    ap.add_argument('--all',action='store_true',help='Also generate a separate file for development/alias rows. Never score these as held out.')
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    start=time.perf_counter()
    rows,data,dev,test=load(args.pkg,args.run)
    keys=sorted((i,n) for (i,n),x in rows.items() if i in test and x['status']=='abstain')
    check(len(keys)==5992,'abstention count')
    if args.all:
        keys+=sorted((i,n) for (i,n),x in rows.items() if i not in test and x['status']=='abstain')
        check(len(keys)==8352,'all count')
    prefixes=[data[i][:n] for i,n in keys]
    pool=ProcessPoolExecutor(args.workers) if args.workers>1 else None
    answers=map(predict,prefixes) if not pool else pool.map(predict,prefixes,chunksize=32)
    path=args.out/'recovered.jsonl'
    from contextlib import ExitStack
    with ExitStack() as files:
        def writer(p):
            return files.enter_context(p.with_suffix('.tmp').open('w',encoding='utf8',newline='\n'))
        out=writer(path)
        if args.all:other=writer(args.out/'development_only.jsonl')
        for k,((i,n),y) in enumerate(zip(keys,answers,strict=True),1):
            if i not in test:y['split']='dev' if i in dev else 'alias'
            (out if i in test else other).write(json.dumps(dict(id=i,input=n,**y),separators=(',',':'))+'\n')
            if k%1000==0: print(k, 'of',len(keys), round(time.perf_counter()-start,2),'s',flush=True)
    if pool:pool.shutdown()
    path.with_suffix('.tmp').replace(path)
    if args.all:(args.out/'development_only.tmp').replace(args.out/'development_only.jsonl')
    print('Finished',len(keys),round(time.perf_counter()-start,2),'s')
if __name__=='__main__':main()
