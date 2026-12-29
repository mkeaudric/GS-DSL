"""Recompute 10A using its saved ranker. Compare predictions and raw hit counts."""
import json,sys
from collections import Counter
from base.rank import select
from base.corpus import sha
from common import *
def main():
    a=args('Audit 10C against original 9F and replayed 10A predictions')
    rows,data,dev,test,B,changes=grab(a)
    metrics=read(a.out/'metrics.json')
    check(sha(a.out/'predictions.jsonl')==metrics['predictions_sha256'],'prediction hash')
    check(sha(a.stageB/'evidence'/'recovered.jsonl')=='6668f29efbf133775d1e7c367ec224f825bfedef39d809a1b182de6a8e2fce58','10B hash')
    m=read(HERE/'base'/'model.json')
    P={(x['id'],x['input']):x['prediction'] for x in map(json.loads,(a.out/'predictions.jsonl').read_text().splitlines())}
    audit={}
    for n in (15,25):
        scores=Counter()
        for i in sorted(test):
            row=rows[i,n];t=list(data[i][n:n+10])
            old=row['prediction'];p=select(data[i][:n],row.get('retrieved_forecasts',[]),old,m)
            check(p==changes.get((i,n),old),'10A mismatch')
            b=B.get((i,n),{}).get('forecast',p)
            for k,v in [('9F',old),('10A',p),('10B',b)]:
                scores[k+'_next1']+=bool(v) and v[0]==t[0]
                scores[k+'_next10']+=v==t
            c=P[i,n];scores['10C_next1']+=c==t[0]
            scores['10C_budget_strict']+=row['status'] not in ('timeout','error') and c==t[0]
        ref=metrics[str(n)]['all']
        check((scores['10B_next1'],scores['10C_next1'],scores['10B_next10'])==(ref['10B'],ref['10C'],ref['B_next10']),'incorrect totals')
        audit[str(n)]=dict(scores)
    print(audit)
    (a.out/'audit.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
