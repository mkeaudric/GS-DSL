"""Exact-prefix templates. Construction uses no OEIS rows, identifiers or targets."""
from math import gcd, isqrt, lcm
from itertools import accumulate
from collections import Counter
from functools import lru_cache

LIMIT=250_000
def sieve(n):
    p=bytearray(b'\x01')*(n+1)
    p[:2]=b'\0\0'
    for i in range(2,isqrt(n)+1):
        if p[i]:p[i*i::i]=bytes((n-i*i)//i+1)
    return p
P=sieve(LIMIT)
PR=[i for i,b in enumerate(P) if b]
def diff(a):return tuple(y-x for x,y in zip(a,a[1:]))
def radix(x,b):
    v=0;j=1
    while x:
        x,t=divmod(x,b);v+=t*j;j*=10
    return v

def templates():
    # Generate candidate sequences from finite parameter ranges; offset handled in index().
    for b in range(2,11):
        for power in range(1,5):
            yield ('base',b,power),[radix(n**power,b) for n in range(43)]
        for j in range(1,6):
            yield ('expbase',b,j),[radix((j+1)**n,b) for n in range(43)]
    for m in range(2,129):
        for v in range(2, min(21,m+3)):
            yield ('powmod',v,m),[pow(n,v,m) for n in range(43)]
            yield ('expmod',v,m),[pow(v,n,m) for n in range(43)]
        yield ('gcd',m),[gcd(m,n) for n in range(43)]
        yield ('lcm',m),[lcm(m,n) for n in range(43)]
        yield ('div',m),[m//n for n in range(1,44)]
        yield ('rem',m),[m%n for n in range(1,44)]
    for m in range(2,1001):
        s=isqrt(m)
        if s*s==m:continue
        a=s;d=1;r=0;cf=[]
        for _ in range(43):
            cf.append(a);r=d*a-r;d=(m-r*r)//d;a=(s+r)//d
        yield ('sqrt_cf',m),cf
        yield ('sqrt_digits',m),list(map(int,str(isqrt(m*10**88))))
        for plus in (0,1):
            yield ('beatty',m,plus),[isqrt(m*n*n)+plus for n in range(1,44)]
    for k in range(1,65):
        for h in range(k):
            yield ('prime_index',k,h),PR[h:h+43*k:k]
    for k in range(1,129):
        for h in range(k):
            if gcd(h,k)!=1:continue
            a=[]
            for q in range(h,LIMIT+1,k):
                if P[q]:
                    a.append(q)
                    if len(a)==43:break
            yield ('prime_class',k,h),a
            yield ('prime_affine_index',k,h),[(p-h)//k for p in a]
    for k in range(1,31):
        for h in range(-30,31):
            if gcd(h,k)!=1:continue
            a=[]
            for p in PR:
                q=k*p+h
                if q>LIMIT:break
                if q>=2 and P[q]:
                    a.append(p)
                    if len(a)==43:break
            yield ('prime_pair',k,h),a
            yield ('prime_pair_image',k,h),[k*p+h for p in a]
    for b in range(2,17):
        for j in range(1,b):
            for k in range(1,5):
                yield ('radix_digits',b,j,k),[(n//(b**(k-1)))%b for n in range(0,43*j,j)]
    # Digit filters over increasing integers, primes and squares.
    for kind,base in [('N',range(1,30000)),('P',PR),('sq',[i*i for i in range(1,10001)])]:
        items=[(x,str(x)) for x in base]
        def runs(name,fun):
            buf={}
            for x,s in items:
                for k in fun(s):
                    v=buf.setdefault(k,[])
                    if len(v)<43:v.append(x)
            for k,v in buf.items():
                if len(v)>=25:yield (kind,name,k),v
        yield from runs('contains',lambda s:set(s))
        yield from runs('not_contains',lambda s:set('0123456789')-set(s))
        yield from runs('digit_sum',lambda s:[sum(map(int,s))])
        yield from runs('substring',lambda s:{s[j:j+2] for j in range(len(s)-1)})
        yield from runs('count',lambda s:[(c,s.count(c)) for c in set(s)])
        yield from runs('distinct',lambda s:[len(set(s))])
        yield from runs('sorted',lambda s:[(s==''.join(sorted(s)),s==''.join(sorted(s,reverse=True)))])
        yield from runs('palindrome',lambda s:[s==s[::-1]])
        yield from runs('prefix',lambda s:[s[:1],s[:2]] if len(s)>1 else [s])
        for k in range(2,10):
            yield from runs('sum_mod'+str(k),lambda s:[sum(map(int,s))%k])
    for b in range(2,11):
        for p in (1,2,3):
            digits=''.join(str(radix(i**p,b)) for i in range(1,50))
            yield ('concat',b,p),list(map(int,digits[:43]))
    for b in range(2,17):
        for k in range(2,17):
            nums=[k**j for j in range(43)]
            yield ('digit_sum_exp',b,k),[sum((x//(b**i))%b for i in range(x.bit_length()+1)) for x in nums]

@lru_cache(maxsize=1)
def index():
    # Store a short key and verify every match using the complete observed prefix.
    table={}
    for name,vals in templates():
        seq=tuple(vals)
        if len(seq)<25:continue
        for off in range(min(9,len(seq)-24)):
            if len(set(seq[off:off+15]))<=1:continue
            table.setdefault(seq[off:off+10],[]).append((name,off,seq))
    return table

def recurrence(a):
    # Fraction-free elimination for a short integer recurrence with an invertible
    # final Hankel block. Every fitted equation is then checked using integers.
    n=len(a)
    for d in range(1,min(n//2,11)+1):
        mat=[list(a[i:i+d+1]) for i in range(n-2*d,n-d)]
        ok=True
        for j in range(d):
            t=next((k for k in range(j,d) if mat[k][j]),None)
            if t is None:ok=False;break
            mat[j],mat[t]=mat[t],mat[j]
            x=mat[j];pivot=x[j]
            for k in range(j+1,d):
                y=mat[k];w=y[j]
                if not w:continue
                h=gcd(pivot,w);p=pivot//h;q=w//h
                v=[p*b-q*c for b,c in zip(y,x)]
                g=gcd(*v)
                mat[k]=[z//g for z in v] if g>1 else v
        if not ok:continue
        coef=[0]*d
        for j in reversed(range(d)):
            row=mat[j]
            val,rem=divmod(row[-1]-sum(row[k]*coef[k] for k in range(j+1,d)),row[j])
            if rem or abs(val)>256:ok=False;break
            coef[j]=val
        if not ok or coef[0]==0 or sum(map(abs,coef))>512:continue
        def step(v):return sum(x*y for x,y in zip(coef,v))
        if any(step(a[j:j+d])!=a[j+d] for j in range(n-d)):continue
        if n-2*d<2 and sum(map(abs,coef))>20:continue
        y=list(a)
        for _ in range(10):y.append(step(y[-d:]))
        return ('linear',*coef),tuple(y[n:])
    return None

def restore(layers,y):
    for old in reversed(layers):
        y=tuple(accumulate(y,initial=old[-1]))[1:]
    return y

def structural(prefix):
    a=tuple(prefix); n=len(a)
    if n not in (15,25): raise ValueError('expected 15 or 25 terms')
    layers=[];b=a
    for order in range(4):
        matches=[]
        for name,off,seq in index().get(b[:10],()):
            if seq[off:off+len(b)]==b and len(seq)>=off+len(b)+10:
                matches.append((('template',order,name,off),restore(layers,seq[off+len(b):off+len(b)+10])))
        if matches:
            mode=Counter(p for _,p in matches).most_common(1)[0][0]
            return next(pair for pair in matches if pair[1]==mode)
        layers.append(b);b=diff(b)
    # An integer recurrence over the original sequence or its differences.
    for k,b in enumerate(layers[:3]):
        r=recurrence(b)
        if r:return ('rec',k,r[0]),restore(layers[:k],r[1])
    # Product of finite differences at lags p and q. Require several checks.
    for k,b in enumerate(layers):
        for s in range(2,len(b)-max(4,len(b)//3)+1):
            for p in range(1,s//2+1):
                q=s-p
                if all(b[j]==b[j-p]+b[j-q]-b[j-s] for j in range(s,len(b))):
                    y=list(b)
                    for _ in range(10):y.append(y[-p]+y[-q]-y[-s])
                    return ('lagdiff',k,p,q),restore(layers[:k],tuple(y[-10:]))
    return None
