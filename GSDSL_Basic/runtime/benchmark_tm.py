"""GS-DSL Stage 5 benchmark; Python 3.10+, standard library only."""
import argparse, csv, hashlib, json, re, sys, time
from collections import defaultdict, Counter
from functools import lru_cache
from itertools import product
from pathlib import Path
import gsdsl_stage5 as gs
URL='https://raw.githubusercontent.com/B0Gec/Diofantos/oeis/julia/urb-and-dasco/OEIS_easy.txt'
if hasattr(sys,'set_int_max_str_digits'): sys.set_int_max_str_digits(0)

def read_data(path):
    rows=[]
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'): continue
        m=re.fullmatch(r'(A\d{6})\s+,(-?\d+(?:,-?\d+)*),?\s*',line)
        if not m: raise ValueError(f'Invalid row: {line[:80]}')
        rows.append((m[1],[int(x) for x in m[2].split(',')]))
    if len({a for a,_ in rows})!=len(rows): raise ValueError('Duplicate IDs')
    return rows

@lru_cache(None)
def static_index(n):
    direct,macro=defaultdict(list),defaultdict(list)
    for r in gs.grammar([0]*n):
        if r.family not in ('cycle','newton'): direct[tuple(r.terms(n))].append(r)
    for h,a,b,u,d,obs in product(range(2),range(2),range(2),range(2),range(2),('all','zero')):
        for m in (2,3):
            r=gs.Rule('macro',(m,gs.Rule('walk',(h,a,b,u,d,obs))))
            macro[tuple(r.terms(n))].append(r)
    return direct,macro

def direct_cached(prefix):
    n=len(prefix); matches=set(static_index(n)[0].get(tuple(prefix),()))
    for period in range(1,min(6,n)+1):
        r=gs.Rule('cycle',(tuple(prefix[:period]),))
        if r.terms(n)==prefix: matches.add(r)
    row=list(prefix); coeff=[]
    for degree in range(min(5,n)):
        coeff.append(row[0]); row=[b-a for a,b in zip(row,row[1:])]
        if min(coeff)>=0:
            r=gs.Rule('newton',(tuple(coeff),))
            if r.terms(n)==prefix: matches.add(r)
    r=gs.recurrence_model(prefix)
    if r is not None:
        assert r.terms(n)==prefix; matches.add(r)
    return matches

def synth_cached(prefix):
    if not prefix or any(type(v)!=int or v<0 for v in prefix): raise ValueError('nonnegative integer prefix required')
    matches=direct_cached(prefix)
    for c in (1,2):
        base=gs.inverse_binomial(prefix,c)
        if min(base)<0: continue
        for r in direct_cached(base):
            q=gs.Rule('binomial',(c,r)); assert q.terms(len(prefix))==prefix; matches.add(q)
    matches.update(static_index(len(prefix))[1].get(tuple(prefix),()))
    return sorted(matches,key=lambda r:(r.cost(),r.text(),r.family))

def evaluate(rows,mode,verify):
    out=[]
    for n in (15,25):
        if mode=='cached': static_index(n)
        for id,seq in rows:
            t=time.perf_counter(); prefix=seq[:n]; target=seq[n:n+10]
            r=dict(id=id,n_input=n,status='',candidates=0,family=None,dsl=None,prediction=None,target=target,next1=False,next10=False,top5_next10=False,oracle_next10=False,error=None)
            if not target: r['status']='insufficient_terms'
            elif min(prefix)<0: r['status']='unsupported_negative'
            else:
                try:
                    cand=(synth_cached if mode=='cached' else gs.synthesize)(prefix)
                    if verify: assert cand==gs.synthesize(prefix),(id,n,'cache mismatch')
                    r['candidates']=len(cand)
                    if not cand: r['status']='no_candidate'
                    else:
                        preds=[q.terms(n+10)[n:] for q in cand]
                        r.update(status='predicted',family=cand[0].family,dsl=cand[0].text(),prediction=preds[0],next1=preds[0][0]==target[0],next10=len(target)==10 and preds[0]==target,top5_next10=len(target)==10 and target in preds[:5],oracle_next10=len(target)==10 and target in preds)
                except AssertionError: raise
                except Exception as e: r.update(status='error',error=repr(e))
            r['seconds']=time.perf_counter()-t; out.append(r)
    return out

def summarize(results):
    out={}
    for n in (15,25):
        rr=[r for r in results if r['n_input']==n]; total=len(rr)
        out[str(n)]={'total':total,'statuses':dict(Counter(r['status'] for r in rr)),'counts':{k:sum(r[k] for r in rr) for k in ('next1','next10','top5_next10','oracle_next10')},'coverage':sum(r['status']=='predicted' for r in rr)/total,'available_next1':sum(len(r['target'])>=1 for r in rr),'available_next10':sum(len(r['target'])==10 for r in rr),'runtime_seconds':sum(r['seconds'] for r in rr)}
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('dataset'); p.add_argument('--output',default='results.json'); p.add_argument('--allow-subset',action='store_true'); p.add_argument('--mode',choices=['original','cached'],default='cached'); p.add_argument('--verify',action='store_true'); a=p.parse_args()
    rows=read_data(a.dataset)
    if not rows or (not a.allow_subset and len(rows)!=10000): p.error('Expected 10,000 unique rows; --allow-subset is for pilot only')
    t=time.perf_counter(); results=evaluate(rows,a.mode,a.verify)
    payload={'source_url':URL,'dataset_sha256':hashlib.sha256(Path(a.dataset).read_bytes()).hexdigest(),'stage5_sha256':hashlib.sha256(Path(gs.__file__).read_bytes()).hexdigest(),'mode':a.mode,'verified_against_original':a.verify,'full_row_count':len(rows)==10000,'wall_seconds':time.perf_counter()-t,'summary':summarize(results),'results':results}
    Path(a.output).write_text(json.dumps(payload,indent=2),encoding='utf-8'); print(json.dumps({k:v for k,v in payload.items() if k!='results'},indent=2))
    with Path(a.output).with_suffix('.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0])); w.writeheader(); w.writerows(results)
if __name__=='__main__': main()
