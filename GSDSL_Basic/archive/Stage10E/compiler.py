"""Translate bounded 10D rule parameters to existing GS-DSL. No suffix input."""
import re
from math import isqrt
from native import digit_test,clock,emit
from synthesis import residue_source
from base.structure import PR

def machine(names,seeds,next_values,obs):
    def cat(v):return ','.join(map(str,v))
    return f'state Q({cat(names)})\nstart 1 as Q({cat(seeds)})\nat Q: emit Q({cat(next_values)}) weight 1 after 1 when 1\nobserve Q: {obs}\n'

def scan(x,test,value='x',step=1000,inc=1):
    # stride slots permit bounded search. Landing on a sample while still
    # searching raises a domain error. Idle jumps never skip a boundary.
    r=f'mod(level,{step})'
    s=f'''view stride {step//100}
view stride 100
state W(x)
state S(x)
start 1 as W({x})
at W: emit S(x+{inc}) weight 1 after 1 when eq({r},0)
at S: emit W(x) weight 1 after 1 when {test}
at S: emit S(x+{inc}) weight 1 after 1 when eq({test},0)
observe W: {value}
observe S: exact(0,le(1,{r}))
'''
    prev=0
    for j in (2048,512,128,32,8,2,1):
        if j>=step:continue
        s+=f'at W: emit W(x) weight 1 after {j} when le({prev+1},{r})*le({r},{step-j})\n'
        prev=step-j
    return s

def prime(x,limit=250000):
    # The primitive prime() has a 10,000 argument limit. Use bounded trial division.
    divs=','.join(f'le({q*q},{x})*eq(mod({x},{q}),0)' for q in PR if q*q<=limit)
    return f'le(2,{x})*eq(add({divs}),0)+exact(0,le({x},{limit}))'

def digit_function(x,b,k,width):
    if k==1:return f'digitsum({x},{b})'
    def term(j):
        d=f'mod(floor({x},{b**j}),{b})'
        if k==0:return f'{10**j}*{d}'
        if k==2:return f'({d}+1-le({b**j},{x}))' if j else d
        if k==3:return f'pow({d},2)'
        return f'le(1,{d})'
    return ('*' if k==2 else '+').join(term(j) for j in range(width))

def filter_digits(x,f,p):
    # For a positive decimal sum <= 9, move one unit left from the
    # lowest nonzero digit and put its remaining units in the ones place.
    if f=='N' and p[0]=='digit_sum' and 1<=p[1]<=9 and x>0:
        t='pow(10,v(x,10))'
        d=f'mod(floor(x,{t}),10)'
        return machine(['x'],[x],[f'x+(10-{d})*{t}+{d}-1'],'x')
    b=10;out='x';step=1000
    if f in ('N','P','sq'):
        kind,k=p
        kind={'digit_sum':'sum','contains':'has','not_contains':'avoid'}.get(kind,kind)
        if kind.startswith('sum_mod'):t=[int(kind[7:]),k];kind='sumres'
        else:t=k if kind in ('count','sorted') else [k]
        if kind in ('has','avoid','count'):t=list(map(int,t))
    else:b,kind,*t=p
    if kind in ('encoded','prime_encoded','sum_prime_encoded'):
        if b>10:return
        test=f'eq(mod(digitsum(x,{b}),2),{t[1]})' if kind=='encoded' else 'prime(x)' if kind=='prime_encoded' else f'prime(digitsum(x,{b}))'
        if kind!='encoded' or not t[0]:x=int(str(x),b);out=digit_function('x',b,0,16)+'+exact(0,le(x,65535))'
    elif kind in ('pal','palindrome'):test=f'eq(eq(reverse(x,{b}),x),{int(t[0])})'
    elif kind=='sumres':test=f'eq(mod(digitsum(x,{b}),{t[0]}),{t[1]})'
    elif kind=='sum':test=f'eq(digitsum(x,{b}),{t[0]})';step=5000 if f=='N' else 1000
    elif kind=='prefix':test=f'eq(firstdigit(x,{b}),{t[0]})'
    elif kind=='sorted':
        def ordered(q):
            def d(j):return f'mod(floor(x,{b**j}),{b})'
            return '*'.join(f'(1-le({b**(j+1)},x)*(1-le({d(j+q)},{d(j+1-q)})))' for j in range(5))
        test=f'eq({ordered(1)},{int(t[0])})*eq({ordered(0)},{int(t[1])})+exact(0,le(x,999999))'
    elif kind=='substring':
        test='le(1,'+'+'.join(f'eq(mod(floor(x,{b**j}),{b*b}),{b*t[0]+t[1]})*le({b**(j+1)},x)' for j in range(15) if b**(j+1)<65536)+')+exact(0,le(x,65535))'
    else:
        if kind in ('distinct','repeated'):
            u='+'.join(digit_test(b,'has',[j]) for j in range(b))
            test=f'eq({u},{t[0]})' if kind=='distinct' else f'eq(eq({u},digitlen(x,{b})),{int(not t[0])})'
        elif kind in ('neither','only'):test=digit_test(b,'has' if kind=='only' else 'avoid',t)+'*'+digit_test(b,'avoid',t[1:])
        else:test=digit_test(b,{'frequency':'count','or':'either'}.get(kind,kind),t)
        if not test:return
        cap=1
        while cap<=max(2100,3*b**3):cap*=b
        test+=f'+exact(0,le(x,{cap-1}))'
    if f=='P':
        test=re.sub(r'\bx\b','nthprime(x)',test)
        x=PR.index(x)+1;out='nthprime(x)';step=3000
    if f=='sq':x=isqrt(x);out='x*x';test=re.sub(r'\bx\b','(x*x)',test)
    if f=='prime_digits':test='prime(x)*('+test+')'
    return scan(x,test,out,step)

def merge(f,p):
    # Successor search in a monotone 64 by 64 array. Distinct axis values
    # guarantee that the first 64 ranks fit within the array.
    if f=='smooth':
        u,v=p;fun=f'pow({u},i)*pow({v},j+eq(j,-1))';first=1;sent=(u*v)**64+1
    else:
        e,u,v,t=p;fun=f'{u}*pow(i+{t},{e})+{v}*pow(j+{t},{e})'
        first=(u+v)*t**e;sent=(u+v)*65**e+1
    return f'''view stride 2
view stride 100
state Q(x,b,i,j)
start 1 as Q({first},{sent},0,63)
at Q: emit Q(x,b,i+1,j) weight 1 after 1 when le(i,63)*le(0,j)*le({fun},x)
at Q: emit Q(x,({fun}),i,j-1) weight 1 after 1 when le(i,63)*le(0,j)*le(x+1,{fun})*le({fun},b)
at Q: emit Q(x,b,i,j-1) weight 1 after 1 when le(i,63)*le(0,j)*le(x+1,{fun})*le(b+1,{fun})
at Q: emit Q(x,b,i,j) weight 1 after 1 when (1-le(i,63)*le(0,j))*le(mod(level,200),198)
at Q: emit Q(b,{sent},0,63) weight 1 after 1 when eq(mod(level,200),199)
observe Q: x+exact(0,le(level,12799))
'''

def composition(a,b,mode,off):
    # Multiply the generating-function denominator by 1-z for an infinite tail.
    ok=lambda i:(i in (a,b) if mode=='allowed' else (a<=i<=b)!=(mode=='not_range'))
    c=[int(ok(i)) for i in range(1,b+1)]
    if mode=='not_range':c=[1+c[0]]+[y-x for x,y in zip(c,c[1:]+[1])]
    d=len(c);z=[1]
    for n in range(1,d+off):z.append(sum(z[n-j] for j in range(1,n+1) if ok(j)))
    names=[f'r{j}' for j in range(d)]
    update='+'.join(f'({v}*r{d-j-1})' for j,v in enumerate(c) if v) or '0'
    return machine(names,z[off:],names[1:]+[update],'r0')

def local_product(f,p):
    parts=[]
    for q in PR:
        if q>64:break
        vals=[1]
        for j in range(1,7):
            if q**j>64:break
            if f=='divisor_poly':
                h,k,s=p;y=sum((s*q**h)**i for i in range(j//k+1))
            else:
                kind,h,a,b=p;t=q**h
                y=((t+a)**j+b*(j-1),t**(j-1)*(t+a)+b*(j-1),sum(t**i for i in range(j+1))+a*j+b,(a*j+b)*t,(t**j+a)*(1 if j==1 else b),sum((t+a)**i for i in range(j+1))+b)[kind]
            vals.append(y)
        parts.append('(1'+''.join(f'+({y-x})*eq(mod(level+1,{q**j}),0)' for j,(x,y) in enumerate(zip(vals,vals[1:]),1))+')')
    return clock('*'.join(parts)+'+exact(0,le(level,63))')

def rows(f,p):
    a,b,c,kind=p;L=18
    names=[f'r{i}' for i in range(L)]
    old=lambda i:names[i] if 0<=i<L else '0'
    if f=='row_feedback':
        new=[('1','(s+1)','pow(2,s)')[kind]]
        for i in range(1,L):new.append(f'({a}*{old(i-1)}+{b}*{old(i)}+{c}*{new[-1]})')
        step=1
    else:
        step=2 if kind==0 else 1
        def entry(j):return f'({a}*{old(j-2)}+{b}*{old(j-1)}+{c}*{old(j)})'
        if kind==3:return
        new=[entry(i+int(kind==2)) for i in range(L)]
    args=','.join(names);update=','.join(f'le({i+1},s+{step})*{e}' for i,e in enumerate(new))
    obs='+'.join(f'eq(k,{i})*{x}' for i,x in enumerate(names))
    return f'''state Q(k,s,{args})
start 1 as Q(0,1,1{',0'*(L-1)})
at Q: emit Q(k+1,s,{args}) weight 1 after 1 when le(k+2,s)
at Q: emit Q(0,s+{step},{update}) weight 1 after 1 when eq(k+1,s)
observe Q: {obs}+exact(0,le(s,{L}))
'''

def shift_euler(f,p,off):
    if f=='euler_pair':
        m,h,j,inv=p
        weight=lambda i:int((i%m in (h,j))!=inv)
    else:
        distinct,b,c=p
        ok=lambda i:int(c<=i<=b if f=='part_cap' else i%b!=c)
        weight=lambda i:ok(i)-(ok(i//2) if distinct and i%2==0 else 0)
    B=[sum(k*weight(k) for k in range(1,j+1) if j%k==0) for j in range(1,65)]
    v=[1]
    for m in range(1,off+1):v.append(sum(x*y for x,y in zip(B,reversed(v)))//m)
    names=[f'r{i}' for i in range(64)]
    expr='+'.join(f'({b}*{x})' for b,x in zip(B,names) if b)
    return machine(names,list(reversed(v))+[0]*(64-len(v)),[f'exact({expr},level+{off+1})']+names[:-1],f'r0+exact(0,le(level,{64-off}))')

def recursive(f,p,off,invert):
    base,seed,a,b,c,m=p
    def expr(j):
        if f=='radix_rec':return f'({a if j%base==m else b}*s{j//base}+{c+int(j%base==m)})'
        return f'({a}*s{j-1}+{b}*s{j//base}+{c*(1,j%base,int(j%base==0))[m]})'
    names=[f's{i}' for i in range(64)]
    init=[seed]
    if off:init.append((a if 1%base==m else b)*seed+c+int(1%base==m) if f=='radix_rec' else a*seed+b*seed+c*(1,1,0)[m])
    init+=[0]*(64-len(init))
    updates=['s0']+[expr(i) for i in range(1,64)]
    if invert:
        regs=[f'r{i}' for i in range(62)]
        assert f=='radix_rec' and init[off]==1
        term='-('+'+'.join(f'{x}*{expr(i+1+off)}' for i,x in enumerate(regs))+')'
        return machine(regs+names,[1]+[0]*61+init,[term]+regs[:-1]+updates,'r0+exact(0,le(level,62))')
    obs='+'.join(f'eq(level,{i-off})*s{i}' for i in range(off,64))
    return machine(names,init,updates,obs+f'+exact(0,le(level,{63-off}))')

def compile_rule(a,rule):
    lib,name,off,view,_=rule
    f,*p=name;z=f'(level+{off})';src=None
    if f in ('digits','N','P','sq','prime_digits','digit_extra'):src=filter_digits(a[0],f,p)
    elif f=='composition':src=composition(*p,off)
    elif f in ('prime_power','divisor_poly'):src=local_product(f,p)
    elif f in ('sum_power','smooth'):src=merge(f,p)
    elif f in ('radix_rec','recursive'):
        src=recursive(f,p,off,view=='reciprocal')
        if view=='reciprocal':return src
    elif f in ('base','expbase','digit_fn','digit_exp'):
        b,h=p[:2];k=0 if len(p)==2 else p[2]
        expr=f'pow({z},{h})' if f in ('base','digit_fn') else f'pow({h+int(f=="expbase")},{z})'
        width=1;top=64**h if f in ('base','digit_fn') else (h+int(f=='expbase'))**64
        while b**width<=top:width+=1
        if width>100:return
        src=clock(digit_function(expr,b,k,width)+f'+exact(0,le({z},64))')
    elif f=='pair':
        i,j,op,ref=p
        x=f'(r+{i})';y=f'(r-k+{j})' if ref else f'(k+{j})'
        result={'min':f'{x}*le({x},{y})+{y}*(1-le({x},{y}))','max':f'{y}*le({x},{y})+{x}*(1-le({x},{y}))','sum':x+'+'+y,'mod':f'mod({x},{y}+eq({y},0))','div':f'floor({x},{y}+eq({y},0))'}[op]
        src=machine(['r','k'],[0,0],['r+eq(r,k)','(k+1)*(1-eq(r,k))'],result)
    elif f=='concat':
        b,h=p
        src=f'''state Q(i,t)
start 1 as Q(1,0)
at Q: emit Q(i,t-1) weight 1 after 1 when le(1,t)
at Q: emit Q(i+1,digitlen(pow(i+1,{h}),{b})-1) weight 1 after 1 when eq(t,0)
observe Q: mod(floor(pow(i,{h}),pow({b},t)),{b})
'''
    elif f in ('prime_pair','prime_pair_image','prime_affine_index','prime_class','composite'):
        k,h=p;x=a[0];out='x';inc=k
        if f in ('prime_pair_image','prime_pair'):
            if f=='prime_pair_image':out=f'({k}*x+{h})';x=(x-h)//k
            test=f'prime(x)*({prime(f"({k}*x+{h})",90000)})';inc=1
        elif f=='prime_affine_index':test=prime(f'({k}*x+{h})',64000);inc=1
        elif f=='prime_class':test=prime('x',64000)
        else:test='eq(prime(x),0)'
        src=scan(x,test,out,1000,inc)
    elif f=='prime_two_mod':
        m,j,k,u=p;src=scan(a[0],f'prime(x)*eq(eq(mod(x,{m}),{j})+eq(mod(x,{m}),{k}),{1-u})')
    elif f=='power_filter':
        m,k,h=p;src=scan(a[0],f'eq(eq(gcd(pow(x,{k})-1,{m}),1),{h})',step=100)
    elif f.startswith('quadratic_prime'):
        j,h,t=p;arg=f'({j}*x*x+{t*h})'
        x=a[0] if f.endswith('index') else isqrt((a[0]-t*h)//j)
        src=scan(x,prime(arg),'x' if f.endswith('index') else arg,100)
    elif f=='prime_sum_prime':
        k,j,h=p;src=scan(a[0],f'prime(x)*prime(digitsum({j}*x+{h},{k}))',step=100)
    elif f=='prime_gap':
        delta,op,s=p;x=PR.index(a[0])+1-s
        gap='(nthprime(x+1)-nthprime(x))'
        test={'eq':f'eq({gap},{delta})','le':f'le({gap},{delta})','ge':f'le({delta},{gap})'}[op]
        src=scan(x,test,f'nthprime(x+{s})')
    elif f=='prime_square_residue':return residue_source(a[0],(p[0],2,p[1],off))
    elif f in ('row_convolution','row_feedback'):src=rows(f,p)
    elif f=='gf_quadratic' and p[1]==0:src=clock(f'pow({p[0]},level)')
    elif f in ('part_skip','part_cap','euler_pair') and off:src=shift_euler(f,p,off)
    elif f=='euler_residue' and view=='reciprocal':
        m,h,u,k=p
        return emit(a,[lib,[f,m,h,-u,-k],off,'raw',[]])
    if not src:return
    if view=='raw':return src
    if view in ('euler','bin1','bin-1'):return 'view stride 1\ntransform '+('euler' if view=='euler' else 'binomial:'+view[3:])+'\n'+src
