"""Reproduce the actual GS-DSL Basic Stage10D search + Stage10E selector."""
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
row=next(l for l in a.data.read_text().splitlines() if l.split()[0]=='A052179')
obs=tuple(int(v) for v in row.split()[1].strip(',').split(','))
prefix=obs[:25]
t=time.monotonic()
h=engine.search(prefix)
assert h is not None
rule=h['rule']; z=list(h['forecast'])
selected=select(parse,prefix,z[0],z)
assert tuple(rule[1])==('row_convolution',1,4,1,2)
# The catalog rule is automated. Native emit has no row_convolution branch;
# compile the inferred coefficients to a timed register graph explicitly.
src0=native.emit(prefix,rule)
assert src0 is None
u,v,w,kind=rule[1][1:]
assert kind==2
src=f'''state Q(r,k,t)
start 1 as Q(0,0,0)
at Q: emit Q(r,k,t-1) weight 1 after 1 when le(1,t)
at Q: emit Q(r+1,k-1,r-1) weight {w} after 1 when eq(t,0)*le(1,k)
at Q: emit Q(r+1,k,r) weight {v} after 1 when eq(t,0)
at Q: emit Q(r+1,k+1,r+1) weight {u} after 1 when eq(t,0)
observe Q: eq(t,0)
'''
print(h,selected,src,flush=True)
out={'input':list(prefix),'discovery':h,'selector10e':selected,'native_compiler_supported':False,
     'manual_compilation':src,'engine_sha256':hashlib.sha256(Path(engine.__file__).read_bytes()).hexdigest(),
     'elapsed_search_and_selection_seconds':time.monotonic()-t}
(a.out/'prediction.json').write_text(json.dumps(out,indent=2)+'\n')
(a.out/'A052179.gs').write_text(src)
trace=list(parse(src).terms(len(obs)))
assert selected['block']==list(obs[25:35])
assert trace==list(obs)
out.update(dataset_terms=len(obs),exact_all_dataset_terms=True,exact_holdout=list(obs[25:35]))
(a.out/'result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
