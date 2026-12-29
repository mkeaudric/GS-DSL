"""Paired score audit. Labels are accessed for scoring after forecasts are frozen."""
from common import *
from collections import Counter,defaultdict
from math import isqrt
def main():
    a=args('Evaluate frozen predictions')
    rows,data,dev,test,B,changes=grab(a)
    path=a.out/'predictions.jsonl';pred={}
    for x in map(json.loads,path.read_text().splitlines()):
        key=x['id'],x['input']
        check(key not in pred and type(x['prediction'])==int,'invalid or duplicate forecast')
        pred[key]=x
    check(set(pred)=={(i,n) for i in test for n in (15,25)},'ID mismatch')
    # Match previous sensitivity split on either prefix using only the first 15 terms.
    cf=set()
    for m in range(2,1001):
        b=isqrt(m)
        if b*b==m:continue
        u=0;v=1;terms=[]
        for _ in range(23):
            q=(b+u)//v;terms.append(q);u=q*v-u;v=(m-u*u)//v
        cf.update(tuple(terms[j:j+15]) for j in range(9))
    clean={i for i in test if data[i][:15] not in cf}
    check(len(clean)==6380,'sensitivity split')
    out={'evaluation_ids':len(test),'dev_ids':len(dev),'no_cf_ids':len(clean),
         'predictions_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    reference=read(a.stageB/'evidence'/'report.json')
    for n in (15,25):
        groups=defaultdict(Counter)
        for i in sorted(test):
            key=i,n;x=rows[key];t=list(data[i][n:n+10])
            old=B[key]['forecast'] if key in B else changes.get(key,x['prediction'])
            prev=old[0] if old is not None else None
            y=pred[key];p=y['prediction'];act=y['action']
            cat=p if act=='catalog' else prev
            labels=['all','action_'+act,'status_'+x['status']]
            if key in B:labels.append('previous_'+B[key]['route'])
            if i in clean:labels.append('no_cf')
            if act=='catalog':labels.append('family_'+y['rule'][1][0])
            if old is not None:labels.append('previously_answered')
            for lab in labels:
                s=groups[lab];s['count']+=1;s['10B']+=prev==t[0];s['catalog_only']+=cat==t[0];s['10C']+=p==t[0]
                s['changed']+=p!=prev;s['gain']+=p==t[0] and prev!=t[0];s['loss']+=p!=t[0] and prev==t[0]
                s['wrong_to_wrong']+=prev!=p and p!=t[0] and prev!=t[0]
                s['B_next10']+=old==t
                s['spliced_next10']+=old is not None and [p]+old[1:]==t
        for s in groups.values():
            check(s['10C']-s['10B']==s['gain']-s['loss'],'delta')
            for tag in ('10B','catalog_only','10C','B_next10','spliced_next10'):
                s[tag+'_pct']=round(100*s[tag]/s['count'],5)
            s['delta_pp']=round(100*(s['gain']-s['loss'])/s['count'],5)
        v=groups['all'];b=reference[str(n)]['scores']['full']
        check(v['10B']==b['next1'] and v['B_next10']==b['next10'],'baseline')
        out[str(n)]=groups
        print(n,dict(v))
        for k in sorted(groups):
            s=groups[k]
            if k.startswith('action_') or k=='no_cf' or (k.startswith('family_') and s['changed']>10):
                print(k,s['count'],s['gain'],s['loss'],s['10B_pct'],s['10C_pct'])
    (a.out/'metrics.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n',encoding='utf8')
if __name__=='__main__':main()
