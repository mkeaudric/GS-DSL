"""Paired exact-integer ablation. Stage5 incumbent preserved; 6C may replace
6B recurrence only with a certified equivalent jump, or fill an abstention."""
import argparse,csv,hashlib,json,random,time
from collections import Counter
from pathlib import Path
from math import comb
from benchmark_tm import read_data,synth_cached,static_index
from gsdsl_stage6 import infer,Recurrence,certify_equivalence

def synthetic(seed=617,count=12,n=35):
    rng=random.Random(seed); rows=[]
    for i in range(count):
        r=rng.randint(2,5); c=[rng.randint(-4,4) for _ in range(r)]; c[0]=-rng.randint(1,4)
        a=[rng.randint(-6,6) for _ in range(r)]; a[0]=a[0] or 1
        while len(a)<n: a.append(sum(x*y for x,y in zip(c,a[-r:])))
        rows.append((f'signed_{i:02}',a))
        d=rng.randint(2,5); c=[rng.randint(0,3) for _ in range(d)]; c[-1]=rng.randint(1,3); a=[rng.randint(1,4)]
        while len(a)<n: a.append(sum(c[j-1]*a[-j] for j in range(1,min(d,len(a))+1)))
        rows.append((f'jump_{i:02}',a))
        M=[[[rng.randint(0,1) for _ in range(2)] for _ in range(2)] for _ in range(2)]; M[1][0][0]=1; M[0][1][0]=1
        v=[[0,0] for _ in range(n)]; v[0][0]=1
        for k in range(n):
            for d in (1,2):
                if k+d<n:
                    for s in range(2):
                        for t in range(2): v[k+d][t]+=v[k][s]*M[d-1][t][s]
        rows.append((f'graph_{i:02}',[sum(x) for x in v]))
        k=rng.randint(2,5); shift=rng.randint(1,4); scale=rng.randint(1,5)
        rows.append((f'hyper_{i:02}',[scale*comb(k*j+shift,j) for j in range(n)]))
        d=rng.randint(2,5); c=[rng.randint(-10,10) for _ in range(d)]+[rng.choice([-3,-2,-1,1,2,3])]
        rows.append((f'poly_{i:02}',[sum(c[k]*j**k for k in range(d+1)) for j in range(n)]))
        modulus=rng.choice([97,101,127,131]); a=[rng.randint(2,90)]
        while len(a)<n: a.append((a[-1]**2+7)%modulus)
        rows.append((f'nonlinear_{i:02}',a))
    return rows

def valid(candidates,m,h):
    res=[]
    for r in candidates:
        try: pred=r.terms(m+h)[m:]
        except (ArithmeticError,OverflowError): continue
        if len(pred)==h and all(type(x)==int for x in pred): res.append((r,pred))
    return res

def evaluate(rows,lengths=(15,25),h=10):
    out=[]
    for m in lengths:
        static_index(m)
        for id,seq in rows:
            a=seq[:m]; truth=seq[m:m+h]; t=time.perf_counter()
            old=valid(synth_cached(a),m,h) if len(a)==m and min(a)>=0 else []
            t5=time.perf_counter()-t; t=time.perf_counter()
            b,c=infer(a,'6C') if len(a)==m else ([],[]); bv=valid(b,m,h); cv=valid(c,m,h); tbc=time.perf_counter()-t
            stages=[old,old+bv,old+bv+cv]
            if stages[1] and isinstance(stages[1][0][0],Recurrence):
                base=stages[1][0][0]; eq=[pair for pair in cv if certify_equivalence(base,pair[0])]
                if eq: stages[2]=eq+[(r,p) for r,p in stages[2] if (r,p) not in eq]
            certified_graphs=[j for j,_ in cv if any(certify_equivalence(r,j) for r,_ in bv if r.family=='linear_Q')]
            certified=bool(certified_graphs)
            best_graph=certified_graphs[0] if certified else None
            for stage,cands in zip(('5','6B','6C'),stages):
                best,pred=cands[0] if cands else (None,None)
                out.append(dict(id=id,n_input=m,stage=stage,next1=bool(pred and truth and pred[0]==truth[0]),next10=len(truth)==h and pred==truth,coverage=bool(cands),top5_next10=len(truth)==h and any(p==truth for _,p in cands[:5]),oracle_next10=len(truth)==h and any(p==truth for _,p in cands),family=best.family if best else None,dsl=best.text() if best else None,prediction=pred,target=truth,baseline_candidates=len(old),rec_candidates=len(bv),jump_candidates=len(cv),certified_jump=certified if stage=='6C' else False,jump_dsl=best_graph.text() if stage=='6C' and best_graph else None,jump_states=best_graph.dim if stage=='6C' and best_graph else None,jump_delay=best_graph.delay if stage=='6C' and best_graph else None,stage5_seconds=t5,added_inference_seconds=tbc))
    return out

def summarize(results):
    d={}
    for m in sorted({r['n_input'] for r in results}):
        for stage in ('5','6B','6C'):
            rr=[r for r in results if r['n_input']==m and r['stage']==stage]
            d[f'{m}/{stage}']={'total':len(rr),**{k:sum(r[k] for r in rr) for k in ('next1','next10','coverage','top5_next10','oracle_next10','certified_jump')},'available_next10':sum(len(r['target'])==10 for r in rr),'families':dict(Counter(r['family'] or 'none' for r in rr))}
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('dataset',nargs='?'); p.add_argument('--allow-subset',action='store_true'); p.add_argument('--synthetic',action='store_true'); p.add_argument('--output',default='stage6_results.json'); p.add_argument('--lengths',nargs='+',type=int,default=[15,25]); args=p.parse_args()
    if args.synthetic: rows=synthetic(); source='synthetic seed 617, six families, 12 each'
    else:
        if not args.dataset: p.error('dataset required')
        rows=read_data(args.dataset); source=hashlib.sha256(Path(args.dataset).read_bytes()).hexdigest()
        if len(rows)!=10000 and not args.allow_subset: p.error('expected 10000 rows')
    t=time.perf_counter(); rr=evaluate(rows,args.lengths); report=dict(source=source,solver_sha256={f:hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest() for f in ('gsdsl_stage5.py','gsdsl_stage6.py','benchmark_stage6.py')},input_rows=len(rows),wall_seconds=time.perf_counter()-t,summary=summarize(rr),results=rr)
    if args.synthetic: report['by_family']={f:summarize([r for r in rr if r['id'].startswith(f+'_')]) for f in ('signed','jump','graph','hyper','poly','nonlinear')}
    Path(args.output).write_text(json.dumps(report,indent=2)); print(json.dumps({k:v for k,v in report.items() if k not in ('results','by_family')},indent=2))
    with Path(args.output).with_suffix('.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rr[0])); w.writeheader(); w.writerows(rr)
if __name__=='__main__': main()
