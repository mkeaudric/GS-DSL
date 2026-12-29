"""Generate bounded forecasts and freeze them before scoring."""
import argparse,json,time
from pathlib import Path
from base.corpus import load,sha,check
from engine import search,execute,tables
from policies import choose
ROOT=Path(__file__).resolve().parent
def args():
    p=argparse.ArgumentParser()
    p.add_argument('package',type=Path,help='9F directory')
    p.add_argument('run',type=Path,help='9F log directory')
    p.add_argument('--out',type=Path,default=Path('replay10D'))
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    return a
def records(path):
    r={}
    for row in map(json.loads,path.read_text(encoding='utf8').splitlines()):
        k=row['id'],row['input']
        check(k not in r,'duplicate '+str(k));r[k]=row
    return r
def prepare(a):
    r,d,dev,test=load(a.package,a.run)
    prior=ROOT/'prior'
    C,B,S=[records(prior/f) for f in ['predictions.jsonl','recovered.jsonl','switches10a.jsonl']]
    ks={(i,n) for i in test for n in (15,25)}
    check(set(C)==ks and len(S)==114 and set(B)=={k for k in ks if r[k]['status']=='abstain'},'prior split')
    return d,{k:(C[k]['prediction'], B[k]['forecast'] if k in B else S[k]['new'] if k in S else r[k]['prediction'],r[k]['status']) for k in sorted(ks)}
def main():
    a=args();start=time.perf_counter();d,prior=prepare(a)
    print('Catalog sizes',list(map(len,tables())),flush=True)
    with (a.out/'predictions.tmp').open('w',encoding='utf8',newline='\n') as out:
        for (i,n),(old1,old10,_) in prior.items():
            prefix=d[i][:n]
            h=search(prefix)
            p,q,action=choose(prefix,old1,old10,h)
            row=dict(id=i,input=n,next1=p,block=q,action=action)
            if action=='program':
                check(execute(h['rule'],n+10)==prefix+tuple(q),'round trip failed')
                row.update({k:v for k,v in h.items() if k!='forecast'})
            out.write(json.dumps(row,separators=(',',':'))+'\n')
    (a.out/'predictions.tmp').replace(a.out/'predictions.jsonl')
    print(len(prior),round(time.perf_counter()-start,3),sha(a.out/'predictions.jsonl'))
if __name__=='__main__':main()
