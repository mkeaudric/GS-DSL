"""Fresh fixed-seed draws after search freeze, with replacement, no dedup."""
from pathlib import Path
import sys,random,collections,json,multiprocessing as mp
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from graph89g import TreeSpec,tree_index
from stage89g import discover
from gsdsl_stage7c2 import source,parse
root=Path(__file__).resolve().parent/'results'
def draws():
    rng=random.Random(190912)
    for d in (2,3,4,5):
        for j in range(100):
            label=rng.randrange(2)
            S=TreeSpec(d,label,tuple((i,t,rng.choice((1,2,5,6,10))) for i in range(d) for t in (i,(i+1)%d)))
            yield d,j,S
def test(task):
    d,j,S=task
    a=parse(source(S.graph())).terms(35)
    assert tuple(a)==S.terms(35)
    cs,stats=discover(a[:25])
    return dict(d=d,j=j,root=S.root,actions=S.actions,terms=a,linear=int(any('certificate' in c and c['prediction']==a[25:] for c in cs)),picked=int(bool(cs) and cs[0]['prediction']==a[25:]),issued=int(bool(cs)),oracle=int(any(c['prediction']==a[25:] for c in cs)),cap=bool(stats.get('truncated') or stats.get('tree4_truncated')),families=[c['family'] for c in cs])
if __name__=='__main__':
    tree_index()
    with mp.Pool(6) as pool:
        rows=list(pool.imap(test,draws(),2))
    (root/'trees.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    for d in (2,3,4,5):
        s=[r for r in rows if r['d']==d];print(d,len(set(tuple(r['terms']) for r in s)),{k:sum(r[k] for r in s) for k in ('linear','picked','issued','oracle','cap')})
