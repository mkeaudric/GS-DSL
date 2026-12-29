"""The four frozen 10E choices, inferred only from the input vector."""
from math import gcd
from functools import lru_cache
from engine import inverse_euler
from base.structure import P,PR
from native import clock

def roots(a):
    n=len(a)
    if min(a)<0 or max(a)>15 or not a[0] or len(set(a))<3:return
    for b in (10,2,3,4,5,6,7,8,9,11,12,13,14,15,16):
        if b<=max(a) or b**n<10**10:continue
        v=0
        for x in a:v=v*b+x
        for d in (1,2,3):
            unit=b**(n-d)
            for k in range(2,41):
                power=unit**k
                lo=(v**k+power-1)//power
                if lo>10000:break
                if lo<2 or lo*power>=(v+1)**k or (v//unit)**k==lo:continue
                return b,d,k,lo,a[0]

def radical_source(p):
    b,d,k,m,first=p
    denom=b**(k*(d-1))
    return f'''view stride {b}
state Q(x,s)
start 1 as Q({first},{m})
at Q: emit Q({b}*x,{b**k}*s) weight 1 after 1 when eq(mod(level,{b}),0)
at Q: emit Q(x+le({denom}*pow(x+1,{k}),s),s) weight 1 after 1 when le(1,mod(level,{b}))
observe Q: mod(x,{b})
'''

def euler_rule(a):
    if a[0]!=1 or min(a)<0 or max(a)>10**6:return
    w=inverse_euler(a)[1:]
    if not set(w)<={0,1}:return
    parts=tuple(i for i,x in enumerate(w,1) if x)
    if len(parts)==4 and parts[-1]<=12:return 'four_parts',parts
    if 2<=len(parts)<=8 and parts[-1]<=len(a)-6 and parts[-1]<=16:return 'finite_parts',parts

def partition_source(parts):
    expr='eq(level,0)+'+'+'.join(f'eq(level,{x})' for x in parts)
    return 'view stride 1\ntransform euler\n'+clock(expr)

@lru_cache(maxsize=1)
def residues():
    bank={}
    for k in range(2,11):
        for m in range(2,121):
            for mode in (0,1,2,3):
                v=[]
                for prime in PR[:700]:
                    g=gcd(prime-1,k)
                    if mode>=2 and g!=k:continue
                    if (pow(m,(prime-1)//g,prime)==1)==bool(mode%2):
                        v.append(prime)
                        if len(v)==56:break
                if len(v)>=35:
                    for off in (0,1):
                        bank.setdefault(tuple(v[off:off+10]),[]).append(((m,k,mode,off),tuple(v[off:])))
    return bank

def residue_rule(a):
    if min(a)<2 or max(a)>10000 or any(x>=y for x,y in zip(a,a[1:])) or not all(P[x] for x in a):return
    hits={}
    for p,v in residues().get(a[:10],()):
        if v[:len(a)]==a and len(v)>=len(a)+10:hits.setdefault(v[:len(a)+10],p)
    if len(hits)==1:return next(iter(hits.values()))

def residue_source(first,p):
    m,k,mode,off=p
    ok=f'eq(eq(z,1),{mode%2})'
    if mode>=2:ok+=f'*eq(gcd(x-1,{k}),{k})'
    return f'''view stride 20
view stride 100
state W(x)
state S(x)
state M(x,e,b,z)
start 1 as W({first})
at W: emit S(x+1) weight 1 after 1 when eq(mod(level,2000),0)
at W: emit W(x) weight 1 after 50 when le(1,mod(level,2000))*le(mod(level,2000),1950)
at W: emit W(x) weight 1 after 1 when le(1951,mod(level,2000))
at S: emit S(x+1) weight 1 after 1 when eq(prime(x),0)
at S: emit M(x,exact(x-1,gcd(x-1,{k})),{m},1) weight 1 after 1 when prime(x)
at M: emit M(x,floor(e,2),mod(b*b,x),mod(z*(1+mod(e,2)*(b-1)),x)) weight 1 after 1 when le(1,e)
at M: emit W(x) weight 1 after 1 when eq(e,0)*({ok})
at M: emit S(x+1) weight 1 after 1 when eq(e,0)*(1-({ok}))
observe W: x
observe S: exact(0,le(1,mod(level,2000)))
observe M: exact(0,le(1,mod(level,2000)))
'''

def propose(a):
    p=roots(a)
    if p:return 'root_digits',p,radical_source(p)
    e=euler_rule(a)
    if e:
        f,p=e
        return f,p,partition_source(p)
    p=residue_rule(a)
    if p:return 'prime_residue',p,residue_source(a[0],p)
