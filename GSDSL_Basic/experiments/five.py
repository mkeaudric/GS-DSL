"""Post-hoc diagnostic after seeing zero coverage for five types."""
import sys,json,multiprocessing as mp
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from graph89g import cycle_matches
from gsdsl_stage7c2 import parse,source
from stage89g import candkey,Candidate,structure
out=Path(__file__).resolve().parent/'results'
def run(r):
    a=r['terms']
    matches,s=cycle_matches(tuple(a[:25]),5,10,4096,8)
    cs=[]
    for v,g in matches:
        t=source(g.graph())
        assert parse(t).terms(35)==a[:25]+list(v)
        cs.append(dict(program=t,bits=structure(t)[1],source_bits=Candidate(t,v,'typed_tree_5',()).bits,family='typed_tree_5',path=[],prediction=list(v)))
    cs.sort(key=candkey)
    return dict(j=r['j'],issued=bool(cs),hit=bool(cs) and cs[0]['prediction']==a[25:],cap=s['truncated'],oracle=any(c['prediction']==a[25:] for c in cs),stats=s)
if __name__=='__main__':
    rows=[r for r in map(json.loads,(out/'trees.jsonl').read_text().splitlines()) if r['d']==5]
    with mp.Pool(6) as p:rr=list(p.imap(run,rows,1))
    (out/'five.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rr))
    print({k:sum(r[k] for r in rr) for k in ('issued','hit','cap','oracle')})
