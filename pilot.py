from base.corpus import *
from engine import *
from run import args, ROOT
import time
cli=args()
r,d,dev,test=load(cli.package,cli.run)
prior={(x['id'],x['input']):x for x in map(json.loads,open(ROOT/'prior'/'development_only.jsonl'))}
start=time.time()
print([len(x) for x in tables()],time.time()-start,flush=True)
for n in (15,25):
 c=defaultdict(Counter)
 for i in sorted(dev):
    a=d[i][:n];t=d[i][n:n+10];old=tuple(prior.get((i,n),{}).get('forecast',r[i,n]['prediction']) or ())
    h=search(a)
    if not h:continue
    for tag in ('all',h['bank'],h['family'],h['view'],('unique' if h['distinct']==1 else 'multivote')):
        v=c[tag];v['count']+=1;v['correct']+=h['forecast']==t;v['gain']+=h['forecast']==t and old!=t;v['loss']+=old==t and h['forecast']!=t;v['bad1']+=h['forecast'][0]!=t[0]
 print(n,time.time()-start)
 for k,y in c.items():
    if y['count']>=10 or y['gain']>=2:print(k,*y.values())
