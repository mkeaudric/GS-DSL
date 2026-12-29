"""Exact verification of A049060, its HNF/commuting-permutation interpretation,
and the proposed dimension-three refinement."""
from pathlib import Path
from itertools import permutations,product
from collections import Counter
from math import gcd,lcm,factorial
import argparse,sys,json
p=argparse.ArgumentParser()
p.add_argument('--basic',type=Path,required=True)
p.add_argument('--bfile',type=Path,required=True)
p.add_argument('--out',type=Path,default=Path('.'))
a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(a.basic.resolve()/'archive'/'Stage10E'/'runtime'))
from gsdsl_stage7c2 import parse
pairs=[]
for line in a.bfile.read_text().splitlines():
    l=line.strip()
    if l and not l.startswith('#'):
        n,v=map(int,l.split());pairs.append((n,v))
assert [i for i,v in pairs]==list(range(1,len(pairs)+1))
N=len(pairs)
prime=[True]*(N+1);prime[0]=prime[1]=False
spf=list(range(N+1))
rad=[1]*(N+1);phi=list(range(N+1));sgn=[1]*(N+1)
for p in range(2,N+1):
    if prime[p]:
        for n in range(p,N+1,p):
            if n!=p:prime[n]=False
            if spf[n]==n:spf[n]=p
            rad[n]*=p;phi[n]-=phi[n]//p;sgn[n]*=-1

def factors(n):
    while n>1:
        p=spf[n];e=0
        while n%p==0:n//=p;e+=1
        yield p,e

def divs(n):
    ds=[1]
    for p,e in factors(n):ds=[d*p**i for d in ds for i in range(e+1)]
    return sorted(ds)

def h2p(p,e):return sum(p**i for i in range(e+1))
def h3p(p,e):return sum(p**(j+2*k) for k in range(e+1) for j in range(e-k+1))
def a2(n):
    z=1
    for p,e in factors(n):z*=h2p(p,e)-2
    return z
def a3(n):
    z=1
    for p,e in factors(n):z*=h3p(p,e)-3*h2p(p,e)+3
    return z

# Independently calculate the original OEIS signed divisor sum.
signed=[0]*(N+1)
for d in range(1,N+1):
    s=d*sgn[d]
    for n in range(d,N+1,d):signed[n]+=s
assert all(v==a2(n)==sgn[n]*signed[n] for n,v in pairs)
assert list(parse((a.out/'A049060.gs').read_text()).terms(1000))==[v for _,v in pairs[:1000]]

assert list(parse((a.out/'Full_Support_3D.gs').read_text()).terms(1000))==[a3(n) for n in range(1,1001)]

# Enumerate every HNF in dimension 2 up to index 1000, obtain exact pair
# of axis orders directly from the triangular matrix, then validate the
# full histogram (not only qualifying sublattices).
all2=0;qual2=0;refine_checks=0
for n in range(1,1001):
    ds=divs(n);h=Counter()
    for u in ds:
        for b in range(u):
            v=n//gcd(b,u)
            h[u,v]+=1
    expected={(u,v):phi[u*v//n] for u in ds for v in ds if u*v%n==0}
    assert h==expected,(n,h,expected)
    q=sum(c for (u,v),c in h.items() if rad[u]==rad[v]==rad[n])
    assert q==a2(n)
    all2+=sum(h.values());qual2+=q;refine_checks+=len(expected)

# Dimension 3: enumerate upper-triangular column HNFs.
# Columns (d,0,0),(b,e,0),(c,f,g), with 0<=b,c<d, 0<=f<e.
# Determine each axis order from the triangular system.
all3=0;qual3=0
for n in range(1,61):
    total=0;good=0
    for d in divs(n):
        for e in divs(n//d):
            g=n//(d*e)
            for b in range(d):
                u=d
                v=e*d//gcd(b,d)
                for c in range(d):
                    for f in range(e):
                        t=e//gcd(e,f)
                        w=g*t*d//gcd(d,t*c-(t*f//e)*b)
                        total+=1
                        good+=rad[u]==rad[v]==rad[w]==rad[n]
    h3=1
    for p,e in factors(n):h3*=h3p(p,e)
    assert total==h3 and good==a3(n),(n,total,h3,good,a3(n))
    all3+=total;qual3+=good

# Independent brute-force permutation check; graph transitivity is
# tested by reachability using the permutations as directed edges.
def order(q):
    seen=set();ans=1
    for i in range(len(q)):
        if i in seen:continue
        j=i;s=0
        while j not in seen:
            seen.add(j);s+=1;j=q[j]
        ans=lcm(ans,s)
    return ans
def commute(q,r):return all(q[r[i]]==r[q[i]] for i in range(len(q)))
def transitive(qs):
    n=len(qs[0]);seen={0};todo=[0]
    while todo:
        i=todo.pop()
        for q in qs:
            j=q[i]
            if j not in seen:seen.add(j);todo.append(j)
    return len(seen)==n

perm2=[];perm3=[]
for n in range(1,7):
    P=[(q,order(q)) for q in permutations(range(n))]
    P=[(q,u) for q,u in P if rad[u]==rad[n]]
    hist=Counter()
    for q,u in P:
        for r,v in P:
            if commute(q,r) and transitive((q,r)):hist[u,v]+=1
    expected={(u,v):factorial(n-1)*phi[u*v//n] for u in divs(n) for v in divs(n)
              if rad[u]==rad[v]==rad[n] and u*v%n==0}
    assert hist==expected,(n,hist,expected)
    assert sum(hist.values())==factorial(n-1)*a2(n)
    perm2.append({'n':n,'eligible_permutations':len(P),'ordered_pairs_checked':len(P)**2,
                  'qualified_transitive_commuting_pairs':sum(hist.values())})
    if n<=5:
        count=0
        for q,u in P:
            for r,v in P:
                if not commute(q,r):continue
                for s,w in P:
                    if commute(q,s) and commute(r,s) and transitive((q,r,s)):count+=1
        assert count==factorial(n-1)*a3(n)
        perm3.append({'n':n,'ordered_triples_upper_bound':len(P)**3,'qualified_transitive_commuting_triples':count})

# Verify local rational generating function for d=3:
# (1-3p*t+3p^3*t^2)/((1-t)(1-pt)(1-p^2*t)).
gf_checks=0
for p in (2,3,5,7,11,13,17,19):
    loc=[1]+[h3p(p,e)-3*h2p(p,e)+3 for e in range(1,16)]
    D=[1,-(1+p+p*p),p+p*p+p**3,-p**3]
    for e in range(16):
        got=sum(D[j]*loc[e-j] for j in range(min(e,3)+1))
        exp=(1 if e==0 else -3*p if e==1 else 3*p**3 if e==2 else 0)
        assert got==exp
        gf_checks+=1

out=dict(oeis_bfile_count=N,signed_divisor_comparison=N,original_dsl_terms=1000,derived_3d_dsl_terms=1000,
         hnf2_indices_checked=1000,hnf2_lattices_enumerated=all2,hnf2_qualifying_lattices=qual2,
         exact_order_histogram_cells=refine_checks,
         hnf3_indices_checked=60,hnf3_lattices_enumerated=all3,hnf3_qualifying_lattices=qual3,
         commuting_pair_checks=perm2,commuting_triple_checks=perm3,
         local_series_coefficients_checked=gf_checks,
         candidate_3d_first_100=[a3(n) for n in range(1,101)])
(a.out/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
