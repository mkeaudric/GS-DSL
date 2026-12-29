"""Use saved programs without fitting to any extension. Python 3.11+."""
from pathlib import Path
import json,hashlib,sys,collections
root=Path(__file__).resolve().parent
results=root/'results'
results.mkdir(exist_ok=True)
engine=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(engine))
from gsdsl_stage7c2 import parse
from graph89g import verify_certificate,integer_recurrence
from benchmark_tm import read_data
path=Path(sys.argv[2])
assert hashlib.sha256(path.read_bytes()).hexdigest()=='77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e'
data=dict(read_data(path))
assert len(data)==10000 and min(map(len,data.values()))>=35
def records(p):
    with open(p) as f:
        for line in f:yield json.loads(line)
def export(c):
    # Canonical source order is numeric Q-index. D in 8.9G follows pre-rename B-index.
    g=parse(c['program']);cf=c['certificate']
    assert verify_certificate(c['program'],cf)
    k,d=cf['graph_dimension'],cf['recurrence_order']
    names=['Q'+str(i) for i in range(k)]
    assert set(dict(g.observations))==set(names)
    u=[0]*k;B=[[0]*k for _ in names]
    for s,regs,w in g.seeds:
        assert regs==() and type(w)==int and w>=0
        u[names.index(s)]+=w
    for e in g.edges:
        assert not e.registers and e.guard==1 and e.delay==1 and e.bounds is None and type(e.weight)==int and e.weight>=0
        B[names.index(e.source)][names.index(e.target)]+=e.weight
    w=[dict(g.observations)[s] for s in names]
    D=[cf['projection'][i] for i in sorted(range(k),key=lambda i:'B'+str(i))]
    assert cf['recurrence'][-1]==[1] and len(cf['recurrence'])==d+1
    coeff=[-v[0] for v in cf['recurrence'][:-1]]
    return [k,d,*u,*cf['initial'],*w,*coeff,*sum(B,[]),*sum(D,[])]
def write(f,x):
    f.write(' '.join(map(str,x))+'\n')
horizons=(1,10,20,30)
summary={}
for m in (15,25):
    stats=collections.Counter();firstfail=[];longfail=[];seen=set()
    groups=collections.defaultdict(collections.Counter)
    with (results/f'certs{m}.txt').open('w') as fc,(results/f'mutated{m}.txt').open('w') as fm,(results/f'trials{m}.jsonl').open('w') as fr:
        for r in records(Path(sys.argv[3])):
            if r['input']!=m:continue
            i=r['id'];assert i not in seen
            seen.add(i);a=data[i];truth=a[m:m+10];assert r['truth']==truth
            groups[tuple(a[:m])][tuple(truth)]+=1
            old=r['old'];new=r['new']
            cs=r['candidates'];linear=next((c for c in cs if 'certificate' in c),None)
            assert new==(old if old is not None else cs[0]['prediction'] if cs else None)
            for c in cs:
                assert parse(c['program']).terms(m+10)==a[:m]+c['prediction']
            if cs:
                cat = 'solo' if len(cs)==1 else 'agree' if len({tuple(c["prediction"]) for c in cs})==1 else 'disagree'
                stats[cat]+=1
                stats[cat+'_correct']+=int(cs[0]['prediction']==truth)
            if linear:
                flat=export(linear);write(fc,flat)
                bad=flat[:];bad[2+flat[0]+flat[1]]+=1;write(fm,bad)
                assert integer_recurrence(a[:m]).terms(m+10)==a[:m]+linear['prediction']
                # Freeze prefix fit and test every remaining digit available.
                forecast=parse(linear['program']).terms(len(a))[m:]
                correct=next((j for j,(v,t) in enumerate(zip(forecast,a[m:])) if v!=t),len(forecast))
                stats['linear_full']+=int(correct==len(forecast))
                stats['linear_10_then_fail']+=int(10<=correct<len(forecast))
                if correct<10 and len(firstfail)<3:firstfail.append((i,correct+1,forecast[correct],a[m+correct]))
                if 10<=correct<len(forecast) and len(longfail)<3:longfail.append((i,correct+1,forecast[correct],a[m+correct]))
                for h in horizons:
                    if len(a)>=m+h:
                        stats[f'linear_eligible_{h}']+=1;stats[f'linear_exact_{h}']+=int(correct>=h)
            else:correct=None
            for h in horizons:
                if len(a)>=m+h:stats[f'all_eligible_{h}']+=1
            lin=linear['prediction'] if linear else None
            for key,p in [('old',old),('linear',lin),('old_plus_linear',old if old is not None else lin),('new',new)]:
                stats[key+'_issued']+=int(p is not None)
                stats[key+'_next1']+=int(p is not None and p[0]==truth[0])
                stats[key+'_next10']+=int(p==truth)
            stats['forecast_diff_linear']+=int(new!=lin)
            stats['forecast_diff_no_new_trees']+=int(new!=(old if old is not None else lin))
            stats['new_only_vs_lin']+=int(new==truth and lin!=truth)
            stats['lin_only_vs_new']+=int(lin==truth and new!=truth)
            stats['old_covered_new_changed']+=int(old is not None and old!=new)
            stats['tree_only_hit_vs_lin']+=int(lin!=truth and any(c['family'].startswith('89g:typed_tree') and c['prediction']==truth for c in cs))
            stats['certified_chosen_additions']+=int(old is None and new is not None and cs[0] is linear)
            print(json.dumps(dict(id=i,observed=m,available=len(a)-m,correct_before_first_mismatch=correct,old10=old==truth,linear10=lin==truth,combined10=new==truth)),file=fr)
    assert seen==set(data)
    summary[m]=dict(counts=stats,distinct_prefixes=len(groups),ceiling=sum(max(c.values()) for c in groups.values()),ambiguous_rows=sum(sum(c.values()) for c in groups.values() if len(c)>1),conflicting_prefixes=sum(len(s)>1 for s in groups.values()),short_failures=firstfail,late_failures=longfail)
print(json.dumps(summary,indent=2))
(results/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
