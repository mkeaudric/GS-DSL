"""Paired scores and right-censoring by available sequence length."""
from common import *
from select10e import EXPECTED

def score(a,preview=False):
    d,base,arch,rows=inputs(a)
    def get(f):return records(a.out/(f+'.jsonl'))
    check(sha(a.out/'predictions.jsonl')==EXPECTED,'wrong predictions')
    p=get('predictions');new=get('extended');legacy=get('legacy')
    rec={} if preview else get('recovered')
    check(p.keys()==base.keys() and len(p)==14016,'scope')
    check(new.keys()=={k for k,y in p.items() if y['action']=='synthesis'},'new')
    check(len(legacy)==8782 and arch.keys()<=legacy.keys(),'legacy scope')
    u,v=d['A000008'],d['A001312']
    check(u[:50]==v[:50] and (u[50],v[50])==(341,342),'collision')
    for i in ('A000008','A001312'):
        check(p[i,25]['parameters']==[1,2,5,10] and new[i,25]['future'][25]==341,'collision model')
    if not preview:check(rec.keys()=={k for k,y in base.items() if y['action']=='program' and k not in arch},'recovery scope')
    def counts(keys):
        c=Counter()
        for k in keys:
            i,n=k
            one=p[k]['next1'];v=p[k]['block'];b=base[k];t=list(d[i][n:n+10])
            c['count']+=1
            check(type(one)==int and (v is None or len(v)==10),'shape')
            if k in new:check(one==v[0] and new[k]['future'][:10]==v,'new vector')
            else:check(one==b['next1'] and v==b['block'],'fallback')
            for h,y,y0,target in [('one',one,b['next1'],t[0]),('ten',v,b['block'],t)]:
                c[h+'_old']+=y0==target;c[h]+=y==target
                c[h+'_gain']+=y0!=target and y==target;c[h+'_loss']+=y0==target and y!=target
            c['missing']+=v is None
            c['single_first']+=bool(v) and one==t[0]
            c['block_first']+=bool(v) and v[0]==t[0]
            c['disagree']+=bool(v) and one!=v[0]
            c['single_ten']+=bool(v) and [one]+v[1:]==t
        for h in ('one','ten'):check(c[h]==c[h+'_old']+c[h+'_gain']-c[h+'_loss'],'pairing')
        return dict(c)

    def follow(keys):
        out={}
        for h in (10,20,30):
            c=Counter()
            for i,n in keys:
                k=i,n
                future=all_sources[k]['future']
                check(future[:10]==p[k]['block'],'native vector')
                truth=list(d[i][n:n+h])
                c['issued']+=1
                if len(truth)<h:
                    c['short_record']+=1;continue
                c['eligible']+=1
                if len(future)<h:
                    c['execution_limit']+=1;continue
                c['scored']+=1
                c['ten_exact']+=future[:10]==truth[:10]
                c['first_exact']+=future[0]==truth[0]
                c['exact']+=future[:h]==truth
                c['later_failure']+=future[:10]==truth[:10] and future[:h]!=truth
            check(c['issued']==c['short_record']+c['scored']+c['execution_limit'],'horizon counts')
            check(c['later_failure']==c['ten_exact']-c['exact'],'survivors')
            out[h]=dict(c)
        return out

    all_sources={k:v for k,v in (legacy|rec|new).items() if 'future' in v}
    result={'predictions_sha256':EXPECTED,'recovered':sum('future' in x for x in rec.values()),'previous_exports':len(arch)}
    for n in (15,25):
        keys=[k for k in p if k[1]==n];na=[k for k in keys if k in all_sources]
        groups={'all':keys,'new':[k for k in keys if k in new]}
        for f in sorted({x['family'] for x in p.values() if 'family' in x}):
            groups[f]=[k for k in keys if p[k].get('family')==f]
        mult=Counter(d[i][:m] for i,m in keys)
        groups['unique_prefix']=[(i,m) for i,m in keys if mult[d[i][:m]]==1]
        out={tag:counts(v) for tag,v in groups.items()}
        check((out['all']['one_old'],out['all']['ten_old'])==((4804,3249) if n==15 else (4947,3645)),'10D')
        out['native']=follow(na);out['new_programs']=follow(groups['new'])
        out['origins']=dict(Counter(all_sources[k]['origin'] for k in na))
        out['unique_sources_new']=len({p[k]['source'] for k in groups['new']})
        result[str(n)]=out
        print(n,out['all'],out['new_programs'],out['native'])
    u,v=d['A000008'],d['A001312']
    check(u[:50]==v[:50] and (u[50],v[50])==(341,342),'collision')
    for i in ('A000008','A001312'):
        check(p[i,25]['parameters']==[1,2,5,10] and new[i,25]['future'][25]==341,'collision model')
    if not preview:
        (a.out/'metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
if __name__=='__main__':score(args())
