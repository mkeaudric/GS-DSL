"""Bounded search. No IO, training labels, OEIS identifiers, or suffixes."""
from collections import defaultdict,Counter
from functools import lru_cache
from math import comb
from itertools import accumulate
import json
from base.structure import templates,diff
from catalog import families
from expand import triangles,gfs,multiplicative,extra_digits,extra_arithmetic,euler,more,columns

BANKS={'B':templates,'C':families,'tri':triangles,'mult':multiplicative,'gf':gfs,'digit':extra_digits,'arith':extra_arithmetic,'extended':more,'columns':columns}
def key(rule):
    return json.dumps(rule,separators=(',',':'))
@lru_cache(maxsize=1)
def tables():
    buckets=defaultdict(list);seqs={}
    for lib,gen in BANKS.items():
        for name,values in gen():
            v=tuple(values)
            if len(v)<25 or name[0]=='radix_digits':continue
            if name[0]=='affine_triangle' and not any(v[1:15]):continue
            if len(set(v[:20]))<2:continue
            namekey=key((lib,name))
            if namekey in seqs and seqs[namekey]!=v:raise ValueError(name)
            seqs[namekey]=v
            offset={'B':8,'C':3,'gf':2,'mult':1,'tri':0,'digit':2,'arith':2,'extended':1,'columns':0}[lib]
            for j in range(min(len(v)-24,offset+1)):
                if len(set(v[j:j+15]))>=3:
                    buckets[v[j:j+10]].append((lib,name,j,v))
    return buckets,seqs

def binomial(v,sign):
    return tuple(sum(comb(i,j)*sign**(i-j)*v[j] for j in range(i+1)) for i in range(len(v)))
def reciprocal(v):
    f=[1]
    for k in range(1,len(v)):f.append(-sum(v[j]*f[-j] for j in range(1,k+1)))
    return tuple(f)
def inverse_euler(v):
    u=[0]*len(v);w=[1]
    for k in range(1,len(v)):
        u[k]=k*v[k]-sum(u[j]*v[k-j] for j in range(1,k))
        q,r=divmod(u[k]-sum(j*w[j] for j in range(1,k) if k%j==0),k)
        if r:raise ArithmeticError('Euler inversion failed')
        w.append(q)
    return tuple(w)
def views(a):
    yield 'raw',a,()
    d=diff(a)
    yield 'sum',d,(a[0],)
    yield 'sum2',diff(d),(a[0],d[0])
    if a[0]==1:
        yield 'euler',inverse_euler(a),()
        yield 'reciprocal',reciprocal(a),()
    for s in (1,-1):yield 'bin'+str(s),binomial(a,-s),()
def apply(view,seed,v):
    if view=='raw':return v
    if view=='sum':return tuple(accumulate(v,initial=seed[0]))
    if view=='sum2':return tuple(accumulate(accumulate(v,initial=seed[1]),initial=seed[0]))
    if view=='reciprocal':return reciprocal(v)
    if view=='euler':return tuple(euler(v))
    if view.startswith('bin'):return binomial(v,int(view[3:]))
    raise ValueError(view)
def execute(program,length):
    lib,name,off,view,seed=program
    v=tables()[1][key((lib,name))]
    used=length-len(seed)
    if used<0 or off<0 or off+used>len(v):raise ValueError('outside generator window')
    return apply(view,seed,v[off:off+used])
def search(a):
    a=tuple(a);n=len(a)
    if n not in (15,25):raise ValueError('unsupported prefix')
    buckets=tables()[0]
    for view,v,seed in views(a):
        options={}
        for lib,name,j,s in buckets.get(v[:10],()):
            stop=j+len(v)
            if stop+10>len(s) or s[j:stop]!=v:continue
            if lib=='tri' and name[0]=='affine_triangle' and view!='raw':continue
            if len(set(v))<3:continue
            # Each full stored trace after the offset has one vote.
            signature=s[j:j+40]
            if signature in options:continue
            code=(lib,name,j,view,seed)
            out=apply(view,seed,s[j:stop+10])
            if out[:n]!=a:raise ArithmeticError('round trip')
            options[signature]=(code,out[n:])
        if not options:continue
        count=Counter(y for rule,y in options.values());y,num=count.most_common(1)[0]
        if 2*num<=len(options):return None
        rule=next(k for k,p in options.values() if p==y)
        return dict(rule=rule,forecast=y,view=view,bank=rule[0],family=rule[1][0],support=num,matched=len(options),distinct=len(count))
    return None
