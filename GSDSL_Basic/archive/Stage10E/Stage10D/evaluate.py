"""Score previously saved forecasts with paired counts and fixed denominators."""
from collections import Counter,defaultdict
from math import isqrt
from run import args,prepare,records,check,sha,json

def main():
    a=args();d,prior=prepare(a)
    path=a.out/'predictions.jsonl';pred=records(path)
    check(pred.keys()==prior.keys(),'scope')
    cf=set()
    for m in range(2,1001):
        b=isqrt(m)
        if b*b==m:continue
        u=0;v=1;terms=[]
        for _ in range(23):
            q=(b+u)//v;terms.append(q);u=q*v-u;v=(m-u*u)//v
        cf.update(tuple(terms[j:j+15]) for j in range(9))
    out={'predictions_sha256':sha(path)}
    for n in (15,25):
        groups=defaultdict(Counter)
        for (i,l),(b1,b10,status) in prior.items():
            if n!=l:continue
            y=pred[i,n];p=y['next1'];q=y['block'];t=list(d[i][n:n+10])
            check(type(p)==int and (q is None or len(q)==10),'shape')
            tags=['all','action_'+y['action'],'status_'+status]
            if y['action']=='program':
                check(q[0]==p,'inconsistent joint output')
                tags+=['family_'+y['family'],'bank_'+y['bank'],'view_'+y['view']]
            else:check(q==b10,'unexpected block change')
            if d[i][:15] not in cf:tags.append('no_cf')
            if status not in ('timeout','error'):tags.append('within_old_budget_status')
            for tag in tags:
                s=groups[tag];s['count']+=1
                s['block_available']+=q is not None
                s['block_first']+=bool(q) and q[0]==t[0]
                s['different_first']+=bool(q) and q[0]!=p
                for z,old,new,truth in [('one',b1,p,t[0]),('ten',b10,q,t)]:
                    s[z+'_old']+=old==truth;s[z+'_new']+=new==truth
                    s[z+'_changed']+=new!=old
                    s[z+'_gain']+=new==truth and old!=truth
                    s[z+'_loss']+=new!=truth and old==truth
        for tag,s in groups.items():
            for z in ('one','ten'):
                delta=s[z+'_gain']-s[z+'_loss']
                check(delta==s[z+'_new']-s[z+'_old'],'paired counts')
                s[z+'_pp']=round(100*delta/s['count'],5)
                s[z+'_pct']=round(100*s[z+'_new']/s['count'],5)
        s=groups['all']
        check((s['one_old'],s['ten_old'])==((4731,2701) if n==15 else (4854,3151)),'baseline')
        check(s['count']==7008 and groups['no_cf']['count']==6380,'split')
        out[str(n)]=groups
        print(n,dict(s))
        for tag,s in sorted(groups.items()):
            if not tag.startswith(('family_','status_','view_')) or s['ten_gain']>8:
                print(tag,s['count'],s['one_gain'],s['one_loss'],s['ten_gain'],s['ten_loss'],s['ten_new'])
    (a.out/'metrics.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
