"""Finite catalog for ten-term predictions. All parameters are generated without OEIS data."""
from math import gcd, isqrt
from functools import lru_cache
from collections import Counter,defaultdict
from itertools import combinations
from base.structure import P, PR, diff, index

def digits(n,b):
    v=[]
    while n:
        n,r=divmod(n,b);v.append(r)
    return v or [0]

def digit_families():
    for b in range(2,17):
        groups=defaultdict(list)
        def add(key,x):
            if len(groups[key])<44:groups[key].append(x)
        for x in range(0, max(2100,b**3*3)):
            ds=digits(x,b)
            c=Counter(ds)
            for u,v in c.items():
                add(('count',u,v),x)
                add(('has',u),x)
                if P[x]:add(('prime_has',u),x)
            for u,v in combinations(sorted(c),2):
                add(('both',u,v),x)
                add(('multiplicity',u,v,c[u],c[v]),x)
                if P[x]:add(('prime_both',u,v),x)
            for u,v in set(zip(ds,ds[1:])):
                add(('substring',v,u),x)
            add(('sum',sum(ds)),x)
            add(('distinct',len(c)),x)
            if x<1000:
                for u in range(b):
                    if u not in c:add(('avoid',u),x)
                    for v in range(u):
                        if c[u]==c[v]:add(('eq',u,v),x)
                        if c[u]>c[v]:add(('gt',u,v),x)
                        if c[u]<c[v]:add(('gt',v,u),x)
                        if (u in c) != (v in c):add(('xor',u,v),x)
                        if u in c or v in c:add(('either',u,v),x)
                        if u in c and v not in c:add(('only',u,v),x)
                        if v in c and u not in c:add(('only',v,u),x)
        for key,v in groups.items():
            if len(v)>=16:yield ('digits',b,*key),v

def families():
    yield from digit_families()
    # Ordered products of powers and sums of two like powers.
    for u,v in combinations(range(2,33),2):
        vals=sorted({u**i*v**j for i in range(45) for j in range(45-i)})[:44]
        yield ('smooth',u,v),vals
    for e in range(2,15):
        for j in range(1,6):
            for k in range(j,12):
                for start in (0,1):
                    yield ('sum_power',e,j,k,start),sorted({j*i**e+k*h**e for i in range(start,47) for h in range(start,47)})[:44]
    # Partition counts with a fixed range, residue exclusions, or distinct parts.
    def partition(parts,distinct):
        z=[1]+[0]*43
        for p in parts:
            for i in (range(43,p-1,-1) if distinct else range(p,44)):z[i]+=z[i-p]
        return z
    for k in (False,True):
        for b in range(2,31):
            for low in (1,2,3):
                yield ('part_cap',k,b,low),partition(range(low,b+1),k)
            for h in range(b):
                yield ('part_skip',k,b,h),partition([x for x in range(1,44) if x%b!=h],k)
        for a in range(1,15):yield ('part_min',k,a),partition(range(a,44),k)
    for m in range(2,101):
        for h in range(m):
            yield ('composite',m,h),[x for x in range(h,h+120*m,m) if x>=4 and not P[x]][:44]
    for d in range(-100,101,2):
        if d==0:continue
        for sign in (0,1):
            v=[]
            for p in PR:
                if p+d>=len(P):break
                if p+d>=2 and P[p+d]==sign:v.append(p)
                if len(v)==44:break
            yield ('shift_prime',d,sign),v
    for m in range(2,160):
        for h in (0,1):
            v=[p for p in PR[:350] if int(pow(m,(p-1)//2,p)==1)==h]
            yield ('prime_square_residue',m,h),v[:44]
    for j in range(1,9):
        for h in range(1,36):
            for sign in (-1,1):
                v=[x for x in range(1,400) if j*x*x+sign*h>=2 and j*x*x+sign*h<len(P) and P[j*x*x+sign*h]]
                yield ('quadratic_prime_index',j,h,sign),v[:44]
                yield ('quadratic_prime',j,h,sign),[j*x*x+sign*h for x in v[:44]]
    for x in range(1,501):
        z=x;v=[]
        for _ in range(44):
            v.append(z)
            z=z//2 if z%2==0 else 3*z+1
        yield ('hailstone',x),v
    for m in range(2,261):
        r=1;v=[]
        for _ in range(44):q,r=divmod(10*r,m);v.append(q)
        yield ('decimal',m),v

