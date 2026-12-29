"""Run archived Basic portfolio structural synthesizer on only 25 input terms.
The full dataset is used only for the evaluation after prediction."""
import argparse,sys,json,hashlib,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--basic',type=Path,required=True,help='extracted GSDSL_Basic directory')
p.add_argument('--data',type=Path,required=True)
p.add_argument('--out',type=Path,default=Path('.'))
a=p.parse_args()
a.out.mkdir(exist_ok=True,parents=True)
root=a.basic.resolve()/ 'archive'/'Stage10E'
sys.path[:0]=[str(root/'Stage10D'),str(root/'runtime'),str(root)]
import engine,native
from gsdsl_stage7c2 import parse
from select10e import select
# A sequence identifier selects the row, not an input to the discovery algorithm.
row=next(line for line in a.data.read_text().splitlines() if line.split()[0]=='A059366')
arr=tuple(int(x) for x in row.split()[1].strip(',').split(','))
prefix=arr[:25]
start=time.monotonic()
h=engine.search(prefix)
assert h is not None
forecast=list(h['forecast'])
src=native.emit(prefix,h['rule'])
assert src is not None
runtime_trace=list(parse(src).terms(35))
assert runtime_trace==list(prefix)+forecast
selected=select(parse,prefix,forecast[0],forecast)
print('Stage10D:',h,flush=True)
print('Stage10E:',selected,flush=True)
print(src,flush=True)
print('runtime',time.monotonic()-start,flush=True)
# Freeze the forecasts before comparing with withheld values.
out=dict(input=list(prefix),discovery=h,native_source=src,selector10e=selected,engine_sha256=hashlib.sha256(Path(engine.__file__).read_bytes()).hexdigest(),native_sha256=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest())
(a.out/'prediction.json').write_text(json.dumps(out,indent=2)+'\n')
(a.out/'inferred.gs').write_text(src)
assert selected['block']==list(arr[25:35]), 'forecast mismatch'
out['exact_heldout']=list(arr[25:35])
out['dataset_terms']=len(arr)
try:
    actual=list(parse(src).terms(len(arr)))
    out['full_runtime_exact']=actual==list(arr)
except (ValueError,ArithmeticError,RecursionError) as exc:
    out['runtime_limit']=str(exc)
(a.out/'result.json').write_text(json.dumps(out,indent=2)+'\n')
print('FINAL',out,flush=True)
