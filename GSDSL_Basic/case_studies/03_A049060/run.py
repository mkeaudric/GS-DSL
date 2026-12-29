"""Actual GS-DSL Basic Stage10D search + Stage10E selector for A049060."""
import argparse,sys,json,hashlib,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--basic',type=Path,required=True)
p.add_argument('--data',type=Path,required=True)
p.add_argument('--out',type=Path,default=Path('.'))
a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
root=a.basic.resolve()/'archive'/'Stage10E'
sys.path[:0]=[str(root/'Stage10D'),str(root/'runtime'),str(root)]
import engine,native
from select10e import select
from gsdsl_stage7c2 import parse
row=next(l for l in a.data.read_text().splitlines() if l.split()[0]=='A049060')
obs=tuple(int(v) for v in row.split()[1].strip(',').split(','))
prefix=obs[:25]
t=time.monotonic()
h=engine.search(prefix)
assert h is not None
rule=h['rule'];forecast=list(h['forecast'])
chosen=select(parse,prefix,forecast[0],forecast)
assert tuple(rule[1])==('prime_power',2,1,0,-2)
assert native.emit(prefix,rule) is None
# Manually translate the inferred prime-power multiplication to a timed
# factorization graph. s accumulates 1+p+...+p^e, q=p^e. The expression
# 1+(s-3)*le(2,q) is 1 for e=0 and s-2 for e>0.
# A 100-tick serialization is used only on the tested bounded range.
src='''view stride 100
state W(n,a)
state F(n,m,p,q,s,a)
start 1 as W(1,1)
at W: emit F(n+1,n+1,2,1,1,1) weight 1 after 1 when eq(mod(level,100),0)
at W: emit W(n,a) weight 1 after 1 when le(1,mod(level,100))
at F: emit W(n,a*(1+(s-3)*le(2,q))) weight 1 after 1 when eq(m,1)
at F: emit F(n,exact(m,p),p,q*p,s+q*p,a) weight 1 after 1 when le(2,m)*eq(mod(m,p),0)
at F: emit F(n,m,p+1,1,1,a*(1+(s-3)*le(2,q))) weight 1 after 1 when le(2,m)*(1-eq(mod(m,p),0))*le(p*p,m)
at F: emit W(n,a*(1+(s-3)*le(2,q))*(m-1)) weight 1 after 1 when le(2,m)*(1-eq(mod(m,p),0))*(1-le(p*p,m))
observe W: a
'''
print(h,chosen,src,flush=True)
out={'id':'A049060','input':list(prefix),'discovery':h,'selector10e':chosen,
     'native_compiler_supported':False,'manually_translated_dsl':src,
     'engine_sha256':hashlib.sha256(Path(engine.__file__).read_bytes()).hexdigest(),
     'elapsed_search_and_selection_seconds':time.monotonic()-t}
(a.out/'prediction.json').write_text(json.dumps(out,indent=2)+'\n')
(a.out/'A049060.gs').write_text(src)
assert chosen['block']==list(obs[25:35])
trace=list(parse(src).terms(len(obs)))
assert trace==list(obs)
out.update(dataset_terms=len(obs),exact_all_dataset_terms=True,exact_holdout=list(obs[25:35]))
(a.out/'result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
