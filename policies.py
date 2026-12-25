"""Policy chosen from development run. Inputs exclude ID and scores."""
from math import gcd
def short_rule(a):
    # Multiplicative and additive constraints at a composite index.
    n=len(a)
    for offset in (1,0):
        last=n+offset
        if not 1<last<100:continue
        pairs=[(i,j) for i in range(2,last) for j in range(i,last//i+1) if i*j<last and gcd(i,j)==1]
        if len(pairs)<5:continue
        f=lambda k:a[k-offset]
        for op in ('mul','add'):
            if f(1)!=int(op=='mul') or len(set(a))<4:continue
            def combine(i,j):return f(i)*f(j) if op=='mul' else f(i)+f(j)
            if not all(f(i*j)==combine(i,j) for i,j in pairs):continue
            y={combine(i,last//i) for i in range(2,last) if last%i==0 and gcd(i,last//i)==1}
            if len(y)==1:return y.pop(),op+'_index'
    if n==15:
        edge=[a[i*(i+1)//2] for i in range(5)]
        right=[a[(i+1)*(i+2)//2-1] for i in range(5)]
        if len(set(edge))==1 and len(set(a))>=5 and (len(set(right[1:]))==1 or a.count(edge[0])<=7):
            return edge[0],'left_edge'
    return None

def use(hit,n):
    if not hit:return False
    if hit['view']!='raw':return hit['distinct']==1 and hit['view'] in ('reciprocal','euler','bin1','bin-1')
    if n==15 and hit['family'] in ('euler_floor','euler_pair','digit_fn','recursive'):return False
    return True

def choose(a,prior1,prior10,hit):
    if use(hit,len(a)):
        y=hit['forecast']
        return y[0],y,'program'
    alt=short_rule(a)
    if alt is not None:return alt[0],prior10,alt[1]
    return prior1,prior10,'keep'
