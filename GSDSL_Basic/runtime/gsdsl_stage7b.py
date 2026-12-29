"""Bounded arithmetic synthesis. No OEIS IDs or holdout values enter discover()."""
from dataclasses import dataclass
from functools import lru_cache
from math import gcd,isqrt,lcm
from fractions import Fraction
import argparse

def digits(x,b):
    x=abs(x); out=[]
    while x: x,r=divmod(x,b);out.append(r)
    return out or [0]
def prime(x): return x>=2 and all(x%d for d in range(2,isqrt(x)+1))
@lru_cache(None)
def arith(op,x,b=0):
    if op=='id':return x
    if op=='sqrt':return isqrt(x)
    if op=='square':return x*x
    if op=='popcount':return abs(x).bit_count()
    if op=='digitsum':return sum(digits(x,b))
    if op=='digitlen':return len(digits(x,b))
    if op=='firstdigit':return digits(x,b)[-1]
    if op=='reverse':
        y=0
        for d in digits(x,b):y=y*b+d
        return y
    if op=='mod':return x%b
    if op=='floor':return x//b
    if op=='v':
        if x==0:return 0
        k=0
        while x%b==0:x//=b;k+=1
        return k
    if op=='oddpart':return x//(2**arith('v',x,2))
    if op=='prime':return int(prime(x))
    if op=='primepi':return sum(prime(i) for i in range(2,x+1))
    if op=='nthprime':
        if x<1:raise ValueError('nthprime requires positive index')
        i=1;k=0
        while k<x:i+=1;k+=prime(i)
        return i
    if x<1:raise ValueError('positive index required')
    ds=[]
    for d in range(1,isqrt(x)+1):
        if x%d==0:ds.append(d);ds.extend([x//d] if d*d!=x else [])
    if op=='tau':return len(ds)
    if op=='sigma':return sum(ds)
    if op=='phi':return sum(gcd(i,x)==1 for i in range(1,x+1))
    if op=='mobius':
        p=[d for d in ds if prime(d)];return 0 if any(x%(d*d)==0 for d in p) else (-1)**len(p)
    raise ValueError(op)
# Bound primitive arguments so execution never factors huge sequence terms.
@lru_cache(None)
def features(n):
    ops=[(x,0) for x in ('id','sqrt','square','popcount','oddpart','prime','primepi','nthprime','tau','sigma','phi','mobius')]
    ops += [(op,b) for op in ('digitsum','digitlen','firstdigit','reverse','mod','floor','v') for b in range(2,17)]
    result=[]
    for op,b in ops:
        for off in (0,1,2,3):
            try: xs=tuple(arith(op,i+off,b) for i in range(n))
            except ValueError:continue
            result.append((op,b,off,xs))
    return result

def affine(x,y):
    j=next((i for i,v in enumerate(x) if v!=x[0]),None)
    if j is None:return None
    d=x[j]-x[0];v=y[j]-y[0]
    if v%d:return None
    a=v//d;c=y[0]-a*x[0]
    if abs(a)>64 or abs(c)>10000:return None
    if all(a*u+c==v for u,v in zip(x,y)):return a,c

@dataclass(frozen=True)
class ArithmeticRule:
    kind:str
    params:tuple
    initial:tuple=()
    family='arithmetic'
    def terms(self,n):
        p=self.params
        if self.kind=='feature':
            op,b,off,a,c=p;return [a*arith(op,i+off,b)+c for i in range(n)]
        if self.kind=='floor':
            a,b,q=p;return [(a*i+b)//q for i in range(n)]
        out=list(self.initial[:n])
        while len(out)<n:
            x=out[-1];i=len(out)-1
            if self.kind=='modrec':a,b,c,m=p;y=(a*x*x+b*x+c)%m
            elif self.kind=='gcdrec':off,a,c=p;y=x+a*gcd(i+off,x)+c
            elif self.kind=='digitrec':op,b,a,c=p;y=x+a*arith(op,x,b)+c
            else:raise ValueError(self.kind)
            if y.bit_length()>16384:raise ArithmeticError('bit limit')
            out.append(y)
        return out
    def text(self):return f'arithmetic {self.kind} {self.params} initial {self.initial}'
    def cost(self):
        # Fixed opcode overhead + self-delimiting integer parameters; strings fixed operator codes.
        return 8+sum(2*abs(x).bit_length()+3 if isinstance(x,int) else 6 for x in self.params+self.initial)

def discover(prefix,h=10):
    y=tuple(prefix);n=len(y);out=[]
    if n<6:return []
    def add(r):
        try:
            if tuple(r.terms(n))==y:out.append((r,r.terms(n+h)[n:]))
        except (ValueError,ArithmeticError):pass
    for op,b,off,x in features(n):
        ac=affine(x,y)
        if ac:add(ArithmeticRule('feature',(op,b,off,*ac)))
    # floor((p*n+b)/q): infer integer intercept interval for each slope/denominator.
    for q in range(1,65):
        lo=(q*(y[-1]-y[0])-q+1 + n-2)//(n-1);hi=(q*(y[-1]-y[0])+q-1)//(n-1)
        for p in range(lo,hi+1):
            if abs(p)>100000:continue
            low=max(q*v-p*i for i,v in enumerate(y));high=min(q*v+q-1-p*i for i,v in enumerate(y))
            if low<=high:
                # canonical smallest absolute intercept, retain distinct admissible endpoints too
                for b in {low,high,max(low,min(0,high))}:
                    if gcd(gcd(p,b),q)==1:add(ArithmeticRule('floor',(p,b,q)))
    # Modular constraints: m divides all residual differences; enumerate divisors <= 256.
    if min(y)>=0 and max(y)<256:
        for a in range(-2,3):
            for b in range(-4,5):
                res=[v-a*u*u-b*u for u,v in zip(y,y[1:])];g=0
                for t in res[1:]:g=gcd(g,t-res[0])
                if not g:continue
                for m in range(max(2,max(y)+1),257):
                    if g%m==0:add(ArithmeticRule('modrec',(a,b,res[0]%m,m),(y[0],)))
    dif=[v-u for u,v in zip(y,y[1:])]
    for off in range(4):
        ac=affine([gcd(i+off,x) for i,x in enumerate(y[:-1])],dif)
        if ac:add(ArithmeticRule('gcdrec',(off,*ac),(y[0],)))
    if max(abs(x).bit_length() for x in y)<1024:
        for op in ('digitsum','digitlen','firstdigit','reverse','mod','popcount'):
            for b in (range(2,17) if op!='popcount' else (0,)):
                ac=affine([arith(op,x,b) for x in y[:-1]],dif)
                if ac:add(ArithmeticRule('digitrec',(op,b,*ac),(y[0],)))
    return sorted(set((r,tuple(p)) for r,p in out),key=lambda t:(t[0].cost(),t[0].text()))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sequence',nargs='+',type=int);p.add_argument('--horizon',type=int,default=10);a=p.parse_args()
    for r,pred in discover(a.sequence,a.horizon)[:5]:print(r.cost(),r.text(),list(pred))
