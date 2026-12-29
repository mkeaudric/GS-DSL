"""Polynomial observation moment equivalence for affine register graphs.
Exact, conservative syntactic fragment. No nonlinear register updates."""
from math import comb
from gsdsl_stage7c import Graph,View,N
from semantic88 import affine
from gsdsl_stage7d import DOMAIN

def poly(e,r,cap=3):
    z=(0,)*(r+1)
    def mult(a,b):
        out={}
        for u,x in a.items():
            for v,y in b.items():
                k=tuple(i+j for i,j in zip(u,v))
                if sum(k)>cap:raise ValueError('degree bound')
                out[k]=out.get(k,0)+x*y
        return {k:v for k,v in out.items() if v}
    if type(e)==int:return {z:e} if e else {}
    op,*a=e
    if e==N:return {(1,)+(0,)*r:1}
    if op=='reg':
        if not 0<=a[0]<r:raise ValueError('register')
        return {tuple(int(i==a[0]+1) for i in range(r+1)):1}
    if op in ('add','mul'):
        out={} if op=='add' else {z:1}
        for t in a:
            v=poly(t,r,cap)
            if op=='mul':out=mult(out,v)
            else:
                for k,c in v.items():out[k]=out.get(k,0)+c
        return {k:v for k,v in out.items() if v}
    if op=='pow' and type(a[1])==int and 0<=a[1]<=cap:
        v=poly(a[0],r,cap);out={z:1}
        for _ in range(a[1]):out=mult(out,v)
        return out
    if op=='exact' and type(a[1])==int and a[1]:
        v=poly(a[0],r,cap)
        if all(x%a[1]==0 for x in v.values()):return {k:x//a[1] for k,x in v.items()}
    raise ValueError('outside total polynomial fragment')

def dimension(g,cap=3):
    if isinstance(g,View):
        d=dimension(g.graph,cap)
        if d is None or type(g.stride)!=int or g.stride<1:return None
        for t in reversed(g.transforms):
            if t in ('sum','difference'):d+=1
            elif t.startswith('binomial:'):pass
            else:return None
        return d
    if not isinstance(g,Graph):return None
    ar={}
    def bind(s,r):
        if s in ar and ar[s]!=r:raise ValueError('arity')
        ar[s]=r
    try:
        for s,x,w in g.seeds:
            if type(w)!=int or w<0 or any(type(v)!=int for v in x):return None
            bind(s,len(x))
        for e in g.edges:bind(e.target,len(e.registers))
        for e in g.edges:
            if e.source not in ar or e.bounds is not None or e.guard!=1 or type(e.weight)!=int or e.weight<0:return None
            for t in e.registers:affine(t,ar[e.source])
        k=0
        if len(dict(g.observations))!=len(g.observations):return None
        for s,o in g.observations:
            if s not in ar:return None
            k=max(k,max(map(sum,poly(o,ar[s],cap)),default=0))
        return max(1,max((e.delay for e in g.edges),default=1)*sum(comb(r+1+k,k) for r in ar.values()))
    except DOMAIN:return None

def certify(a,b,cap=256):
    if a==b:return dict(status='proved',method='identical_ir',terms=0)
    d,e=dimension(a),dimension(b)
    if d is None or e is None or d+e>cap:return dict(status='unknown',reason='outside_fragment_or_budget')
    try:x,y=a.terms(d+e),b.terms(d+e)
    except DOMAIN:return dict(status='unknown',reason='execution_limit')
    if len(x)!=d+e or len(y)!=d+e:return dict(status='unknown',reason='short_execution')
    for i,(u,v) in enumerate(zip(x,y)):
        if u!=v:return dict(status='different',index=i,left=u,right=v)
    return dict(status='proved',method='polynomial_moment',dimensions=[d,e],terms=d+e)
