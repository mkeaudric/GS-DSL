"""Regenerate the development diagnostics for the four retained branches."""
from common import *
from base.corpus import load
from engine import search
from policies import choose
from select10e import select

def main():
    a=args();parse=parser(a);r,d,dev,_=load(a.package,a.run)
    old=records(HERE/'Stage10D/prior/development_only.jsonl')
    stats=defaultdict(Counter)
    for i in sorted(dev):
        for n in (15,25):
            x=d[i][:n];h=select(parse,x,None,None)
            if h['action']!='synthesis':continue
            s=stats[h['family']+'_'+str(n)];s['tried']+=1
            q=old.get((i,n),{}).get('forecast',r[i,n]['prediction'])
            _,block,g=choose(x,None,q,search(x))
            b=tuple(block or ());t=d[i][n:n+10];y=tuple(h['block'])
            s['hits']+=y==t;s['gain']+=b!=t and y==t;s['loss']+=b==t and y!=t
            s['wrong_first']+=y[0]!=t[0]
    print(dict(stats))
    (a.out/'development.json').write_text(json.dumps(stats,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main()
