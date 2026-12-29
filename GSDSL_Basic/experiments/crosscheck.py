"""Cross-check Lean's trace, ordered parameter vectors and all continuations with 8.9G."""
from pathlib import Path
import itertools, json, re, sys
from collections import Counter
if not __debug__:
    raise RuntimeError("Python assertions must be enabled")
BASE = Path(__file__).resolve().parent
OUT = BASE / 'results'
engine = BASE / 'engine'
sys.path.insert(0, str(engine))
from template89g import synthesize
from gsdsl_stage7c2 import parse

parity = json.loads((engine / 'template_example89g.json').read_text())
specs = {
    'parity': parity,
    'delay': dict(template=parity['template'].replace('after 1 when eq','after @wait@ when eq'),
                  domains=dict(parity['domains'],wait=[1,2,3])),
    'range': dict(template="""state A(x)
start 1 as A(1)
at A: for j in range(@lo@,mod(x,3)+@hi@): emit A(j) weight @mul@ after @delay@ when -1*eq(mod(j+level,2),0)
observe A: x-level
""", domains=dict(delay=[1,2,3],hi=[0,1,2,3],lo=[-1,0,1],mul=[1,2])),
    'hidden': dict(template="""state A()
state B()
start 1 as A()
at A: emit A() weight 1 after 1 when 1
at A: emit B() weight @m@ after @d@ when eq(level,@j@)
at B: emit B() weight 1 after 1 when 1
observe A: 1
observe B: 1
""",domains=dict(d=[1,2,3],j=[4,5,6,7,8],m=[1,2]))
}
records = (OUT / 'lean.txt').read_text().splitlines()
lines = iter(records)
def expect(*args):
    kind, name, *xs = next(lines).split('|')
    row = (kind, name, *map(json.loads, xs))
    if row != args:
        raise AssertionError((row,args))

report = {}
for family, spec in specs.items():
    ds = spec['domains']
    names = sorted(ds)
    truth = []
    for a in itertools.product(*(ds[k] for k in names)):
        env = dict(zip(names,a))
        src = re.sub(r'@(\w+)@',lambda m:str(env[m[1]]),spec['template'])
        ys = parse(src).terms(11)
        expect('T',family,list(a),ys)
        truth.append((list(a),ys))
    stats = Counter(traces=len(truth))
    for m in (2,5,8):
        groups = list(dict.fromkeys(tuple(y[:m]) for _,y in truth))
        for group in groups + [(-777,)*m]:
            obs = list(group)
            r = synthesize(obs,**spec,h=3)
            assert r['exhausted'] and not r['resource_or_parse_rejections']
            sol = [[c['parameters'][k] for k in names] for c in r['candidates']]
            fs = [c['prediction'] for c in r['candidates']]
            assert list(zip(sol,fs)) == [(a,v[m:m+3]) for a,v in truth if v[:m]==obs]
            out = fs[0] if fs and all(v==fs[0] for v in fs) else None
            expect('Q',family,obs,sol,fs,out)
            stats['assignment_checks'] += r['attempted']
            stats['queries'] += 1
            if not fs: stats['empty'] += 1
            elif out is None: stats['disagree'] += 1
            elif len(fs)>1: stats['multiple_agree'] += 1
            else: stats['unique'] += 1
    report[family] = stats
assert next(lines,None) is None
report['total'] = sum(report.values(), Counter())
print(json.dumps(report,indent=2))
(OUT/'crosscheck.json').write_text(json.dumps(report,indent=2)+'\n')
(OUT/'templates.json').write_text(json.dumps(specs,indent=2)+'\n')
