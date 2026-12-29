"""Independent combinatorial enumeration and exact runtime checks."""
import argparse,json,sys
from collections import Counter
from math import comb,prod,factorial
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--basic',type=Path,required=True)
p.add_argument('--out',type=Path,default=Path('.'))
p.add_argument('--bfile',type=Path)
a=p.parse_args()
a.out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(a.basic.resolve()/'archive'/'Stage10E'/'runtime'))
from gsdsl_stage7c2 import parse

def matchings(vertices):
    if not vertices:
        yield ()
        return
    v,*rest=vertices
    for i,w in enumerate(rest):
        for m in matchings(rest[:i]+rest[i+1:]):
            yield ((v,w),)+m

def cycle_sizes(n,m):
    adj=[-1]*(2*n)
    for x,y in m: adj[x]=y;adj[y]=x
    unseen=set(range(2*n))
    sizes=[]
    while unseen:
        v=min(unseen); todo=[v]; seen={v}
        while todo:
            x=todo.pop()
            for w in (x^1,adj[x]):
                if w not in seen: seen.add(w);todo.append(w)
        assert len(seen)%2==0
        unseen-=seen;sizes.append(len(seen)//2)
    return sizes

def brute(n):
    out=Counter()
    for m in matchings(list(range(2*n))):
        sizes=cycle_sizes(n,m)
        for bits in range(1<<len(sizes)):
            k=sum(t for b,t in enumerate(sizes) if (bits>>b)&1)
            i=bits.bit_count()
            out[k,i,len(sizes)-i]+=1
    return out

def stirling(n):
    a=[1]
    for m in range(n):
        b=[0]*(m+2)
        for i,v in enumerate(a): b[i]+=m*v;b[i+1]+=v
        a=b
    return a

def closed(n):
    return Counter({(k,i,j):comb(n,k)*2**(n-i-j)*x*y
        for k in range(n+1) for i,x in enumerate(stirling(k))
        for j,y in enumerate(stirling(n-k)) if x*y})

def row(n):
    return [comb(n,k)*prod(range(1,2*k,2))*prod(range(1,2*(n-k),2)) for k in range(n+1)]

# In the timed graph, t serializes the row and column to the triangular readout.
def refined(i=None,j=None):
    obs='eq(t,0)' if i is None else f'eq(t,0)*eq(i,{i})*eq(j,{j})'
    return ('state Q(r,k,i,j,t)\n'
      'start 1 as Q(0,0,0,0,0)\n'
      'at Q: emit Q(r,k,i,j,t-1) weight 1 after 1 when le(1,t)\n'
      'at Q: emit Q(r+1,k,i,j+1,r) weight 1 after 1 when eq(t,0)\n'
      'at Q: emit Q(r+1,k,i,j,r) weight 2*(r-k) after 1 when eq(t,0)\n'
      'at Q: emit Q(r+1,k+1,i+1,j,r+1) weight 1 after 1 when eq(t,0)\n'
      'at Q: emit Q(r+1,k+1,i,j,r+1) weight 2*k after 1 when eq(t,0)\n'
      f'observe Q: {obs}\n')
results={}
for n in range(7):
    b=brute(n)
    assert b==closed(n),(n,b-closed(n))
    assert sum(b.values())==2**n*factorial(n)
    assert [sum(v for (k0,i,j),v in b.items() if k0==k) for k in range(n+1)]==row(n)
    results[n]={'colored_objects':sum(b.values()),'nonzero_coefficients':len(b)}
flat=[x for n in range(11) for x in row(n)]
s=refined()
assert list(parse(s).terms(len(flat)))==flat
(a.out/'cycle_refined.gs').write_text(s)
checks=0
for i in range(4):
    for j in range(4):
        expected=[closed(n)[k,i,j] for n in range(9) for k in range(n+1)]
        assert list(parse(refined(i,j)).terms(len(expected)))==expected
        checks+=len(expected)
out={'brute_n0_to_6':results,'brute_total_objects':sum(x['colored_objects'] for x in results.values()),'refined_runtime_flat_terms':len(flat),'joint_coefficient_runtime_checks':checks}
(a.out/'cycle_refined_i1_j1.gs').write_text(refined(1,1))
if a.bfile:
    b=[tuple(map(int,l.split())) for l in a.bfile.read_text().splitlines() if l.strip() and not l.startswith('#')]
    expected=[x for n in range(100) for x in row(n)]
    assert all(expected[i]==v for i,v in b)
    out['oeis_bfile_terms']=len(b);out['bfile_last_index']=b[-1][0]
(a.out/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
