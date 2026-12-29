"""Generator families for the bounded 10D search. No OEIS data or external calls."""
from math import comb, gcd, isqrt, prod, factorial
from itertools import accumulate, combinations
from collections import defaultdict
from base.structure import P,PR
from catalog import digits

N=43
def triangle(seed,coeff,n=N):
    # T(r,k)=(a+b*r+c*k)T(r-1,k)+(u+v*r+w*k)T(r-1,k-1).
    a,b,c,u,v,w=coeff
    row=[seed]; out=[seed]
    while len(out)<n:
        r=len(row);left=row+[0];right=[0]+row
        row=[(a+b*r+c*k)*left[k]+(u+v*r+w*k)*right[k] for k in range(r+1)]
        out.extend(row)
    return out[:n]

def triangles():
    forms=[(a,b,c) for b in (-1,0,1,2) for c in (-2,-1,0,1,2) for a in range(-2,5)]
    forms.extend((a,0,0) for a in range(5,13))
    for p in forms:
        for q in forms:
            if not any(p) or not any(q):continue
            if p[1]==-1 and q[1]==-1:continue
            yield ('affine_triangle',*(p+q)),triangle(1,p+q)
    # Row-polynomials of iterated first-order recurrences and pairwise kernels.
    for a in range(-5,11):
        for b in range(-4,6):
            for d in (0,1):
                flat=[]
                for r in range(10):
                    flat.extend(comb(r,k)*(a*r+b)**(r-k)*(r+1 if d else 1)**k for k in range(r+1))
                yield ('row_power',a,b,d),flat[:N]
                yield ('row_reverse',a,b,d),sum((flat[r*(r+1)//2:(r+1)*(r+2)//2][::-1] for r in range(10)),[])[:N]
    for i in range(3):
        for j in range(3):
            for f in ('gcd','sum','mul','xor','mod','min','max','bin','div'):
                for reflect in (0,1):
                    z=[]
                    for r in range(10):
                        for k in range(r+1):
                            x,y=r+i,(r-k if reflect else k)+j
                            z.append({'gcd':gcd(x,y),'sum':x+y,'mul':x*y,'xor':x^y,'mod':x%(y or 1),
                                      'min':min(x,y),'max':max(x,y),'bin':comb(x,y),'div':x//(y or 1)}[f])
                    yield ('pair',i,j,f,reflect),z[:N]

def euler(weights):
    # Product (1-z^j)^(-weights[j]) via its logarithmic derivative.
    s=[0]*len(weights);f=[1]
    for j in range(1,len(weights)):
        for k in range(j,len(weights),j):s[k]+=j*weights[j]
    for k in range(1,len(weights)):
        q,r=divmod(sum(s[j]*f[k-j] for j in range(1,k+1)),k)
        if r:raise ArithmeticError('nonintegral Euler coefficient')
        f.append(q)
    return f

def factors(n):
    p=2;out=[]
    while p*p<=n:
        if n%p==0:
            e=0
            while n%p==0:n//=p;e+=1
            out.append((p,e))
        p+=1
    if n>1:out.append((n,1))
    return out

def multiplicative():
    fs=[factors(n) for n in range(1,N+1)]
    for h in range(5):
        for a in range(-4,7):
            for b in range(-3,5):
                for kind in range(6):
                    def pp(p,e):
                        t=p**h
                        if kind==0:return (t+a)**e+b*(e-1)
                        if kind==1:return t**(e-1)*(t+a)+b*(e-1)
                        if kind==2:return sum(t**i for i in range(e+1))+a*e+b
                        if kind==3:return (a*e+b)*t
                        if kind==4:return (t**e+a)*(1 if e==1 else b)
                        return sum((t+a)**i for i in range(e+1))+b
                    yield ('prime_power',kind,h,a,b),[prod(pp(p,e) for p,e in f) for f in fs]
    for h in range(1,8):
        for k in range(1,10):
            for sign in (-1,1):
                yield ('divisor_poly',h,k,sign),[prod(sum((sign*p**h)**j for j in range(e//k+1)) for p,e in f) for f in fs]

def gfs():
    for mod in range(2,21):
        for h in range(mod):
            for sign in (-1,1):
                for k in (0,1,2):
                    yield ('euler_residue',mod,h,sign,k),euler([1]+[k+sign*int(i%mod==h) for i in range(1,N)])
        for j,k in combinations(range(mod),2):
            for neg in (0,1):
                yield ('euler_pair',mod,j,k,neg),euler([1]+[int((i%mod in (j,k))!=neg) for i in range(1,N)])
    for h in range(-2,4):
        for b in range(-3,5):
            for m in range(1,13):
                yield ('euler_floor',h,b,m),euler([1]+[(h*j+b)//m for j in range(1,N)])
    for j in range(1,18):
        for k in range(j,24):
            for h in (0,1):
                yield ('euler_edit',j,k,h),euler([1]+[int((i in (j,k))==h) for i in range(1,N)])
    # F=1+a*z*F+b*z^d*F^2 subject to F(0)=1.
    for a in range(-4,7):
        for b in range(-5,9):
            for d in range(1,8):
                v=[1]
                for n in range(1,N):
                    v.append(a*v[-1]+b*sum(v[i]*v[n-d-i] for i in range(n-d+1)))
                yield ('gf_quadratic',a,b,d),v
    # F=1+z*(a+b*F)^k. u=F-1 and u=z*(a+b+b*u)^k.
    for k in range(2,9):
        for a in range(-2,5):
            for b in range(1,5):
                f=[1]+[comb(k*n,n-1)*b**(n-1)*(a+b)**((k-1)*n+1)//n for n in range(1,N)]
                yield ('gf_power',k,a,b),f
    # Polynomial of a local and a recursively halved index.
    for base in range(2,9):
        for seed in (0,1):
            for a in (-1,0,1,2):
                for b in (-1,1,2):
                    for c in (-1,0,1):
                        for mode in range(3):
                            f=[seed]
                            for j in range(1,N):
                                f.append(a*f[-1]+b*f[j//base]+c*(1,j%base,int(j%base==0))[mode])
                            yield ('recursive',base,seed,a,b,c,mode),f

def extra_digits():
    for b in range(2,17):
        table=defaultdict(list)
        def add(key,x):
            if len(table[key])<N:table[key].append(x)
        for x in range(max(750,b*b*7)):
            v=digits(x,b)
            key=tuple(sorted(set(v)))
            add(('set',key),x)
            for y in set(v):
                add(('once',y,int(v.count(y)==1)),x)
            add(('pal',v==v[::-1]),x)
            add(('sorted',v==sorted(v),v==sorted(v,reverse=True)),x)
            add(('repeated',len(v)!=len(key)),x)
            add(('prod',prod(v)),x)
            if all(t<10 for t in v):
                w=int(''.join(str(t) for t in v[::-1]))
                for bit in range(2):
                    add(('encoded',bit,sum(v)%2),w if bit==0 else x)
                if P[x]:add(('prime_encoded',),w)
                if P[sum(v)]:add(('sum_prime_encoded',),w)
            if P[x]:
                for y in range(b):
                    if y not in v:add(('prime_no',y),x)
            for m in range(2,min(10,b+3)):
                add(('sum_mod',m,sum(v)%m),x)
                add(('value_sum',m,(x-sum(v))%m),x)
        for key,v in table.items():
            if len(v)>=25:yield ('digit_extra',b,*key),v
        for h in range(1,10):
            for k in range(1,5):
                def trans(x):
                    v=digits(x,b)
                    return (sum(v),prod(v),sum(t*t for t in v),sum(1 for t in v if t!=0))[k-1]
                yield ('digit_fn',b,h,k),[trans(j**h) for j in range(N)]
                yield ('digit_exp',b,h,k),[trans(h**j) for j in range(N)]
    # Rational base expansions and decimal block grouping.
    for b in range(2,13):
        for m in range(2,161):
            t=1;v=[]
            for _ in range(N):q,t=divmod(b*t,m);v.append(q)
            yield ('long_div',b,m),v

def extra_arithmetic():
    for a in range(1,40):
        for b in range(-32,40):
            if gcd(a,b)>1:continue
            for sign in (0,1):
                v=[]
                for p in PR[:1500]:
                    q=a*p+b
                    if q>=len(P):break
                    if q>1 and P[q]==sign:v.append(p)
                    if len(v)==N:break
                if len(v)>=25:yield ('prime_pair_filter',a,b,sign),v
    for a in range(1,31):
        for b in range(1,35):
            yield ('linear_image',a,b),[a*p-b for p in PR[:N]]
            yield ('linear_plus',a,b),[a*p+b for p in PR[:N]]
    for n in range(1,65):
        for k in range(2,7):
            for h in (0,1):
                yield ('power_filter',n,k,h),[x for x in range(1,550) if int(gcd(x**k-1,n)==1)==h][:N]
    # Prime gaps and residue filters on both primes and their indices.
    for m in range(2,31):
        for j in range(m):
            for h in (0,1):
                v=[p for p in PR[:1800] if int(p%m==j)==h][:N]
                if len(v)>=25:yield ('prime_mod',m,j,h),v
    for delta in range(2,52,2):
        for op in ('eq','ge','le'):
            for s in (0,1):
                v=[]
                for j,p in enumerate(PR[:-1]):
                    gap=PR[j+1]-p
                    if (gap==delta if op=='eq' else gap>=delta if op=='ge' else gap<=delta):v.append(PR[j+s])
                    if len(v)==N:break
                if len(v)>=25:yield ('prime_gap',delta,op,s),v

def more():
    # MSB-first recursions on base-b words. Each branch is affine.
    for b in range(2,9):
        for seed in (0,1):
            for u in (-2,-1,0,1,2,3):
                for v in (-1,0,1,2):
                    for c in (-1,0,1):
                        for j in range(b):
                            z=[seed]
                            for i in range(1,N):
                                q,t=divmod(i,b)
                                z.append((u if t==j else v)*z[q]+c+int(t==j))
                            yield ('radix_rec',b,seed,u,v,c,j),z
    # Restricted partitions and compositions, using integer coefficients.
    for a in range(1,21):
        for b in range(a,25):
            for mode in ('not_range','allowed','min_max'):
                ok=[0]+[int(not a<=i<=b if mode=='not_range' else i in (a,b) if mode=='allowed' else a<=i<=b) for i in range(1,N)]
                if mode!='min_max':yield ('partition_range',a,b,mode),euler(ok)
                seq=[1]
                for n in range(1,N):seq.append(sum(seq[n-j]*ok[j] for j in range(1,n+1)))
                yield ('composition',a,b,mode),seq
    # Products of two short geometric sums. Prime exponent factors compose independently.
    fs=[factors(i) for i in range(1,N+1)]
    for a in range(5):
        for b in range(5):
            for c in (-2,-1,1,2):
                for h in (-1,1):
                    yield ('div_convolution',a,b,c,h),[prod(sum((h*p**a)**j*(c*p**b)**(e-j) for j in range(e+1)) for p,e in fact) for fact in fs]
    # Pairwise digit constraints on primes. Keep explicit order in each generated sequence.
    for b in range(2,17):
        sets=defaultdict(list)
        for p in PR[:550]:
            ds=digits(p,b);seen=set(ds)
            def add(k):
                if len(sets[k])<N:sets[k].append(p)
            for j in range(b):
                add(('frequency',j,ds.count(j)))
                for k in range(j):
                    if (k in seen) or (j in seen):add(('or',j,k))
                    if (k in seen) != (j in seen):add(('xor',j,k))
                    if (k not in seen) and (j not in seen):add(('neither',j,k))
                    if (k in seen) and (j not in seen):add(('only',k,j))
                    if (j in seen) and (k not in seen):add(('only',j,k))
            for m in range(2,8):add(('sumres',m,sum(ds)%m))
        for lab,v in sets.items():
            if len(v)>=25:yield ('prime_digits',b,*lab),v
    for k in range(2,17):
        for j in range(1,8):
            for offset in range(-5,6):
                v=[]
                for p in PR[:900]:
                    x=j*p+offset
                    if x>0 and P[sum(digits(x,k))]:v.append(p)
                    if len(v)==N:break
                yield ('prime_sum_prime',k,j,offset),v
    for m in range(2,36):
        for r,s in combinations(range(m),2):
            for inv in (0,1):
                v=[]
                for p in PR[:1200]:
                    if int(p%m in (r,s))!=inv:v.append(p)
                    if len(v)==N:break
                if len(v)>=25:yield ('prime_two_mod',m,r,s,inv),v
    # Subsets of integers satisfying a quadratic form.
    for k in range(1,61):
        for nonzero in (0,1):
            for coprime in (0,1):
                yield ('quadratic_form',k,nonzero,coprime),sorted({x*x+k*y*y for x in range(nonzero,90) for y in range(nonzero,52) if not coprime or gcd(x,y)==1})[:N]
    # Exact decimal blocks of square roots. Never use binary floating point.
    for i in range(2,401):
        if isqrt(i)**2==i:continue
        s=str(isqrt(i*10**(N*10)))
        for w in range(2,6):
            yield ('root_blocks',i,w),[int(s[j:j+w]) for j in range(0,N*w,w)]
            yield ('root_fraction',i,w),[isqrt(i)]+[int(s[j:j+w]) for j in range(len(str(isqrt(i))),N*w,w)][:N-1]

def columns():
    # Pascal-like row widths 1,3,5,... or 1,2,3,..., with feedback across columns.
    for u in range(-2,5):
        for v in range(-3,6):
            for w in range(-2,5):
                for kind in (0,1,2,3):
                    row=[1];z=row[:]
                    while len(z)<N:
                        r=len(row)
                        tmp=[0,0]+row+[0,0]
                        row=[u*tmp[j]+v*tmp[j+1]+w*tmp[j+2] for j in range(r+2)]
                        if kind==1:row=row[:-1]
                        elif kind==2:row=row[1:]
                        elif kind==3:row=row[:(r+1)][::-1]
                        z+=row
                    yield ('row_convolution',u,v,w,kind),z[:N]
    for a in range(-3,6):
        for b in range(-3,6):
            for c in range(-2,4):
                for left in (0,1,2):
                    row=[1];v=row[:]
                    while len(v)<N:
                        z=[(1,len(row)+1,left**len(row))[left]]
                        for j,x in enumerate(row):
                            z.append(a*x+b*(row[j+1] if j+1<len(row) else 0)+c*z[-1])
                        row=z;v+=row
                    yield ('row_feedback',a,b,c,left),v[:N]
