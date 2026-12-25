"""Rebuild every selected program, validating Python and supported GS-DSL rules."""
from run import args,prepare,records,check,json,sha
from engine import execute
from native import emit
from collections import Counter,defaultdict
from policies import choose
import sys,time
def main():
    a=args();start=time.perf_counter()
    sys.path.insert(0,str((a.package/'experiments'/'engine').resolve()))
    from gsdsl_stage7c2 import parse
    d,prior=prepare(a);pred=records(a.out/'predictions.jsonl')
    check(pred.keys()==prior.keys(),'scope')
    counts=defaultdict(Counter)
    with (a.out/'programs.tmp').open('w',encoding='utf8',newline='\n') as out:
        for k,x in pred.items():
            i,n=k;seq=d[i][:n];t=list(d[i][n:n+10]);s=counts[str(n)]
            if x['action']!='program':
                p,v,act=choose(seq,*prior[k][:2],None)
                check((p,v,act)==(x['next1'],x['block'],x['action']),'fallback replay')
                continue
            py=execute(x['rule'],n+10)
            check(py==seq+tuple(x['block']) and x['next1']==py[n],'program mismatch')
            s['python']+=1;s['python_hits']+=x['block']==t
            src=emit(seq,x['rule'])
            if not src:s['unsupported']+=1;continue
            try:trace=tuple(parse(src).terms(n+10))
            except (ValueError,ArithmeticError) as err:
                s['bounded_or_domain']+=1;continue
            if trace!=py:
                raise RuntimeError((i,n,x['rule'],src,trace,py))
            s['native']+=1;s['native_hits']+=x['block']==t
            s['native_gain']+=x['block']==t and prior[k][1]!=t
            s['native_loss']+=x['block']!=t and prior[k][1]==t
            out.write(json.dumps(dict(id=i,input=n,family=x['family'],source=src))+'\n')
    (a.out/'programs.tmp').replace(a.out/'programs.jsonl')
    print(counts,round(time.perf_counter()-start,2))
    (a.out/'verified.json').write_text(json.dumps(counts,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
