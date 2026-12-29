"""Translate supported structural rules to native GS-DSL without encoding the forecast."""
from math import isqrt
from base.structure import diff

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

def clock(obs):
    return 'state Q()\nstart 1 as Q()\nat Q: emit Q() weight 1 after 1 when 1\nobserve Q: '+obs+'\n'

def tri(params):
    a,b,c,u,v,w=params
    return f"""state Q(r,k,z,t)
start 1 as Q(0,0,1,0)
at Q: emit Q(r,k,z,t-1) weight 1 after 1 when le(1,t)
at Q: emit Q(r+1,k,z*({a}+{b}*(r+1)+{c}*k),r) weight 1 after 1 when eq(t,0)
at Q: emit Q(r+1,k+1,z*({u}+{v}*(r+1)+{w}*(k+1)),r+1) weight 1 after 1 when eq(t,0)
observe Q: z*eq(t,0)
"""

def scan(first,step,predicate,upper):
    # One sampled interval: enter scan on the next integer, then test at most step-1.
    # At a sampling boundary an unfinished scan raises, never fabricates a value.
    return f"""view stride {step}
state W(x)
state S(x)
start 1 as W({first})
at W: emit S(x+1) weight 1 after 1 when eq(mod(level,{step}),0)
at W: emit W(x) weight 1 after 1 when le(1,mod(level,{step}))
at S: emit W(x) weight 1 after 1 when {predicate}
at S: emit S(x+1) weight 1 after 1 when eq({predicate},0)
observe W: x
observe S: exact(0,le(1,mod(level,{step}))*le(x,{upper}))
"""

def digit_test(b,kind,args):
    wid=1
    while b**wid<=max(2100,3*b**3):wid+=1
    def count(t):
        terms=[]
        for j in range(wid):
            expr=f'eq(mod(floor(x,{b**j}),{b}),{t})'
            if j and not t:expr=f'le({b**j},x)*'+expr
            terms.append(expr)
        return '('+'+'.join(terms)+')'
    u=count(args[0])
    if kind=='eq':return f'eq({u},{count(args[1])})'
    if kind=='multiplicity':return f'eq({u},{args[2]})*eq({count(args[1])},{args[3]})'
    if kind=='avoid':return f'eq({u},0)'
    if kind=='has':return f'le(1,{u})'
    if kind=='count':return f'eq({u},{args[1]})'
    if kind=='sum':return f'eq(digitsum(x,{b}),{args[0]})'
    if kind in ('both','either','xor'):
        v=count(args[1])
        if kind=='both':return f'le(1,{u})*le(1,{v})'
        if kind=='either':return f'le(1,{u}+{v})'
        return f'eq(le(1,{u})+le(1,{v}),1)'
    return None

def emit(a,program):
    lib,name,off,view,seed=program
    if view not in ('raw','euler','bin1','bin-1'):return
    f,*p=name;z=f'(level+{off})'
    src=source(a,('template',0,name,off))
    if f=='affine_triangle' and not off:src=tri(p)
    elif f in ('decimal','long_div'):
        b,m=(10,p[0]) if f=='decimal' else p
        src=f'state Q(x)\nstart 1 as Q({pow(b,off,m)})\nat Q: emit Q(mod(x*{b},{m})) weight 1 after 1 when 1\nobserve Q: floor(x*{b},{m})\n'
    elif f=='hailstone':
        x=p[0]
        for _ in range(off):x=x//2 if x%2==0 else 3*x+1
        src=f'state Q(x)\nstart 1 as Q({x})\nat Q: emit Q(floor(x,2)) weight 1 after 1 when eq(mod(x,2),0)\nat Q: emit Q(3*x+1) weight 1 after 1 when mod(x,2)\nobserve Q: x\n'
    elif f in ('linear_image','linear_plus'):
        src=clock(f'{p[0]}*nthprime({z}+1)+{p[1] if f=="linear_plus" else -p[1]}')
    elif f in ('euler_residue','euler_pair','euler_floor','euler_edit','part_cap','part_min','part_skip','partition_range') and not off:
        if f=='euler_floor':w=f'floor({p[0]}*level+{p[1]},{p[2]})'
        elif f=='euler_residue':w=f'{p[3]}+{p[2]}*eq(mod(level,{p[0]}),{p[1]})'
        elif f=='euler_pair':w=f'eq(eq(mod(level,{p[0]}),{p[1]})+eq(mod(level,{p[0]}),{p[2]}),{1-p[3]})'
        elif f=='euler_edit':w=f'eq(eq(level,{p[0]})+eq(level,{p[1]}),{p[2]})' if p[0]!=p[1] else f'eq(eq(level,{p[0]}),{p[2]})'
        elif f=='partition_range':
            w=f'1-le({p[0]},level)*le(level,{p[1]})' if p[2]=='not_range' else f'le(1,eq(level,{p[0]})+eq(level,{p[1]}))'
        else:
            def allowed(t):
                if f=='part_cap':return f'le({p[2]},{t})*le({t},{p[1]})'
                if f=='part_min':return f'le({p[1]},{t})'
                return f'(1-eq(mod({t},{p[1]}),{p[2]}))'
            w=allowed('level')
            if p[0]:w+='-eq(mod(level,2),0)*'+allowed('floor(level,2)')
        src='view stride 1\ntransform euler\n'+clock(f'eq(level,0)+le(1,level)*({w})')
    elif view=='raw' and f in ('digits','prime_class','composite','prime_mod','prime_two_mod','prime_pair','prime_pair_filter','prime_digits','shift_prime','digit_extra'):
        if any(x>=y for x,y in zip(a,a[1:])):return
        step=min(100,2+2*max(diff(a)))
        cap=9999;test=None
        if f=='digits':
            test=digit_test(p[0],p[1],p[2:]);cap=max(2100,3*p[0]**3)-1
        if f in ('prime_class','composite','prime_mod'):
            test=f'eq(prime(x),{int(f!="composite")})*eq(eq(mod(x,{p[0]}),{p[1]}),{p[2] if f=="prime_mod" else 1})'
        if f=='prime_two_mod':test=f'prime(x)*eq(eq(mod(x,{p[0]}),{p[1]})+eq(mod(x,{p[0]}),{p[2]}),{1-p[3]})'
        if f in ('prime_pair','prime_pair_filter'):test=f'prime(x)*eq(prime({p[0]}*x+{p[1]}),{p[2] if f=="prime_pair_filter" else 1})'
        if f=='shift_prime':test=f'prime(x)*eq(prime(x+{p[0]}),{p[1]})'
        if f=='digit_extra' and p[1]=='sum_mod':test=f'eq(mod(digitsum(x,{p[0]}),{p[2]}),{p[3]})'
        if f=='digit_extra' and p[1]=='encoded' and p[2]==1:test=f'eq(mod(digitsum(x,{p[0]}),2),{p[3]})'
        if test:src=scan(a[0],step,test,cap)
    if src and view!='raw':src='view stride 1\ntransform '+('euler' if view=='euler' else 'binomial:'+view[3:])+'\n'+src
    return src
