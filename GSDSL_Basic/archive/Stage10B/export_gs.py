"""Translate supported structural rules to native GS-DSL without encoding the forecast."""
from math import isqrt
from structure import diff

def source(prefix,rule):
    family,k,*args=rule
    init=[];update=[];x=tuple(prefix)
    for j in range(k):
        init.append(x[0]);x=diff(x)
    if family in ('rec','lagdiff'):
        if family=='rec':coeff=args[0][1:]
        else:
            p,q=args
            coeff=[0]*(p+q)
            coeff[0]=-1;coeff[p]+=1;coeff[q]+=1
        d=len(coeff);init+=list(x[:d])
        terms=[f'({c}*r{k+j})' for j,c in enumerate(coeff) if c]
        update=[f'r{j}' for j in range(k+1,k+d)]+['+'.join(terms)]
        obs=f'r{k}'
    elif family=='template':
        (kind,*params),off=args
        z=f'(level+{off})'
        if kind=='sqrt_cf':
            m=params[0];b=isqrt(m);r=0;d=1;a=b
            for _ in range(off):
                r=d*a-r;d=(m-r*r)//d;a=(b+r)//d
            init.extend([r,d,a])
            u=f'(r{k+1}*r{k+2}-r{k})'
            v=f'exact({m}-{u}*{u},r{k+1})'
            update=[u,v,f'floor({b}+{u},{v})'];obs=f'r{k+2}'
        elif kind=='sqrt_digits':
            m=params[0];shift=len(str(isqrt(m)))-1
            # sqrt(m*10^(2j)) is computed with two factors to keep exponents small.
            a=f'pow(10,{z})'
            obs=f'mod(floor(sqrt({m}*{a}*{a}),{10**shift}),10)'
        elif kind=='div':obs=f'floor({params[0]},{z}+1)'
        elif kind=='rem':obs=f'mod({params[0]},{z}+1)'
        elif kind=='prime_index':obs=f'nthprime({params[0]}*{z}+{params[1]+1})'
        elif kind=='powmod':obs=f'mod(pow({z},{params[0]}),{params[1]})'
        elif kind=='expmod':obs=f'mod(pow({params[0]},{z}),{params[1]})'
        elif kind=='gcd':obs=f'gcd({params[0]},{z})'
        elif kind=='lcm':obs=f'exact({params[0]}*{z},gcd({params[0]},{z}))'
        elif kind=='beatty':obs=f'sqrt({params[0]}*({z}+1)*({z}+1))+{params[1]}'
        elif kind=='digit_sum_exp':obs=f'digitsum(pow({params[1]},{z}),{params[0]})'
        elif kind=='radix_digits':obs=f'mod(floor({z}*{params[1]},{params[0]**(params[2]-1)}),{params[0]})'
        else:return None
    else:return None
    update=[f'r{j}+'+(f'r{j+1}' if j+1<k else f'({obs})') for j in range(k)]+update
    if k:obs='r0'
    names=','.join('r'+str(j) for j in range(len(init)))
    return (f'state Q({names})\nstart 1 as Q({",".join(map(str,init))})\n'
            f'at Q: emit Q({",".join(update)}) weight 1 after 1 when 1\nobserve Q: {obs}\n')
