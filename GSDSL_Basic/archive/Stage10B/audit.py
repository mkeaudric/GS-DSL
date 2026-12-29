"""Independent checks for the 10B artifacts and a matched sensitivity subset."""
import json,argparse,sys
from pathlib import Path
from collections import Counter
from corpus import load,read,check,sha,HERE

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('pkg',type=Path);ap.add_argument('run',type=Path)
    ap.add_argument('--out',type=Path,default=HERE/'evidence')
    args=ap.parse_args();out=args.out
    rows,data,dev,test=load(args.pkg,args.run)
    sys.path.insert(0,str((args.pkg/'experiments'/'engine').resolve()))
    from gsdsl_stage7c2 import parse
    # Independent generation using a radical's complete quotient, no future terms.
    from math import isqrt
    patterns=set()
    for m in range(2,1001):
        b=isqrt(m)
        if b*b==m:continue
        u=0;v=1;q=[]
        for _ in range(23):
            a=(b+u)//v;q.append(a)
            u=a*v-u;v=(m-u*u)//v
        patterns.update(tuple(q[j:j+15]) for j in range(9))
    clean={i for i in test if data[i][:15] not in patterns}
    def fetch(path):
        z={}
        for line in path.read_text().splitlines():
            x=json.loads(line);key=x['id'],x['input']
            check(key not in z,'duplicates')
            z[key]=x
        return z
    pred=fetch(out/'recovered.jsonl')
    aux=fetch(out/'development_only.jsonl')
    check(not pred.keys()&aux.keys() and set(pred)|set(aux)=={k for k,x in rows.items() if x['status']=='abstain'},'scope')
    check(all(i in test for i,n in pred) and all(i not in test and aux[i,n]['split']==('dev' if i in dev else 'alias') for i,n in aux),'partition')
    programs=fetch(out/'programs.jsonl')
    for (i,n),x in programs.items():
        trace=tuple(parse(x['source']).terms(n+10))
        check(trace==data[i][:n]+tuple(pred[i,n]['forecast']),'source replay')
    report=read(out/'report.json');changes=fetch(HERE/'switches10a.jsonl')
    check(sha(out/'recovered.jsonl')==report['forecasts_sha256'],'digest')
    review={'total_abstain':len(pred)+len(aux),'eval_abstain':len(pred),'auxiliary_counts':dict(Counter(x['split'] for x in aux.values())),'programs_checked':len(programs),'no_sqrt_cf_ids':len(clean),'removed_ids':len(test-clean)}
    for n in (15,25):
        totals=Counter()
        for i in sorted(test):
            key=i,n;old=changes[key]['new'] if key in changes else rows[key]['prediction']
            new=pred[key]['forecast'] if key in pred else old
            t=list(data[i][n:n+10])
            for name,p in [('10A',old),('full',new)]:
                for k in (1,10):
                    h=int(p is not None and p[:k]==t[:k])
                    tag=name+'_next'+str(k);totals[tag]+=h
                    if i in clean:totals['no_cf_'+tag]+=h
        for lab in ['10A','full']:
            for k in ['next1','next10']:
                check(totals[lab+'_'+k]==report[str(n)]['scores'][lab][k],'independent count')
        review[str(n)]=dict(totals)
    print(review)
    (out/'audit.json').write_text(json.dumps(review,indent=2)+'\n')
if __name__=='__main__':main()
