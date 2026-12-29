"""Independent arithmetic checks on the new branch, without benchmark data."""
from common import *
from math import gcd,isqrt
from select10e import EXPECTED

def direct(f,p,n):
    if f in ('four_parts','finite_parts'):
        z=[1]+[0]*(n-1)
        for j in p:
            for t in range(j,n):z[t]+=z[t-j]
        return z
    if f=='root_digits':
        b,d,k,m,first=p
        target=m*b**(k*(n-d))
        l,r=0,b**n
        while r-l>1:
            z=(l+r)//2
            if z**k<=target:l=z
            else:r=z
        return [l//b**i%b for i in reversed(range(n))]
    if f=='prime_residue':
        m,k,mode,off=p
        out=[]
        for q in range(2,10001):
            if any(q%j==0 for j in range(2,isqrt(q)+1)):continue
            if mode>=2 and (q-1)%k:continue
            # Check membership by explicitly enumerating nonzero residues.
            if any(pow(j,k,q)==m%q for j in range(1,q))==bool(mode%2):out.append(q)
            if len(out)>=n+off:return out[off:]
    raise ValueError((f,p))

def main():
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument('--out',type=Path,default=HERE/'evidence')
    dest=cli.parse_args().out
    from functools import lru_cache
    direct_cached=lru_cache(maxsize=None)(direct)
    path=dest/'predictions.jsonl'
    check(sha(path)==EXPECTED,'predictions checksum')
    p=records(path);e=records(dest/'extended.jsonl')
    check(e.keys()=={k for k,x in p.items() if x['action']=='synthesis'},'scope')
    c=Counter()
    for k,r in e.items():
        x=p[k];h=len(r['future'])
        z=direct_cached(x['family'],tuple(x['parameters']),k[1]+h)
        check(z[k[1]:]==r['future'] and r['future'][:10]==x['block'],str(k))
        c[x['family']]+=1
    print('Independent checks',sum(c.values()),c)
if __name__=='__main__':main()
