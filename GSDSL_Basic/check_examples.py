"""Read all .gs files with the original parser and check their first 32 terms."""
from pathlib import Path
from math import comb,factorial,isqrt
from itertools import count
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'runtime'))
from gsdsl_stage7c2 import parse
from gsdsl_stage6e import catalog
def fibonacci(i):
    x,y=0,1
    for _ in range(i):x,y=y,x+y
    return x
def parts(n):
    return sum(1 for a in range(n//10+1) for b in range((n-10*a)//5+1)
               for c in range((n-10*a-5*b)//2+1))
def prime_sequence(N):
    v=[]
    for p in count(61,3):
        if all(p%d for d in range(2,isqrt(p)+1)) and any((k**3)%p==3 for k in range(1,p)):
            v.append(p)
        if len(v)==N:return v
def cbrt(i):
    n=2*10**(3*i);l,h=0,n+1
    while h-l>1:
        m=(l+h)//2
        if m**3<=n:l=m
        else:h=m
    return l%10
def pascal(i):
    n=(isqrt(8*i+1)-1)//2
    return comb(n,i-n*(n+1)//2)
def validate():
    N=32
    primes=prime_sequence(N)
    def cat(i):return comb(2*i,i)//(i+1)
    tests={'fibonacci register fib_delay jump':lambda n:fibonacci(n+1),
        'stride':lambda n:fibonacci(2*n+1),'partition':parts,'prime_filter':primes.__getitem__,
        'signed':lambda n:[1,1,0,-1,-1,0][n%6],'alternate':lambda n:(-1)**n,
        'motzkin':lambda n:sum(comb(n,2*k)*cat(k) for k in range(n//2+1)),
        'cube_root':cbrt,'radix':lambda n:n.bit_count()%2,
        'pascal':lambda n:comb(n,n//2),'pascal_flat':pascal,'interleave':lambda n:(2+n%2)**(n//2),
        'implicit order_a':lambda n:2**(n+1)-1,'order_b':lambda n:(n+2)*2**n//2,
        'cauchy':lambda n:comb(n+3,3),'split quotient':lambda n:2**n,
        'catalan exact_cat':lambda n:cat(n+1),'catalan_paths':cat,
        'factorial':factorial,'delayed':lambda n:1+2*(n>=6),'squares transform':lambda n:(n+1)**2}
    results={}
    for names,expected in tests.items():
        for name in names.split():
            source=(HERE/'examples'/(name+'.gs')).read_text()
            v=list(parse(source).terms(N))
            if v!=[expected(n) for n in range(N)]:raise ValueError((name,v))
            results[name]=v
    assert set(results)=={x.stem for x in (HERE/'examples').glob('*.gs')}
    for name,state,weight,want in [('split','U',1,[1,3,8]),('quotient','W',2,[1,3,9])]:
        z=(HERE/'examples'/(name+'.gs')).read_text()
        line=f'at {state}: emit {state}() weight '
        assert list(parse(z.replace(line+str(weight),line+str(weight+1))).terms(3))==want
    return results
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions must be enabled')
    results=validate()
    print(len(results),'programs checked at 32 levels and both edits verified')
    if '--record' in sys.argv:
        (HERE/'evidence/traces.json').write_text(json.dumps(results,indent=2,sort_keys=True)+'\n')
    else:assert results==json.loads((HERE/'evidence/traces.json').read_text())
    if '--catalog' in sys.argv:
        sizes=[len(catalog(i).paths) for i in range(1,5)]
        print('Canonical paths',sizes)
        assert sizes==[9,82,681,5580]
