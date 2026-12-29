"""Dimension-bound equivalence certificate for total affine register graphs.
Proof concerns unbounded mathematical integer semantics, not resource limits."""
from dataclasses import dataclass
from math import prod
from gsdsl_stage7c import Graph,View,N
from gsdsl_stage7d import DOMAIN

def affine(e,r):
    # Coefficients (constant, local global level, registers...). Reject partial
    # operations and products of nonconstant affine expressions.
    if type(e)==int:return (e,)+(0,)*(r+1)
    if e==N:return (0,1)+(0,)*r
    op,*a=e
    if op=='reg':
        if not 0<=a[0]<r:raise ValueError('register')
        return tuple(int(i==2+a[0]) for i in range(r+2))
    if op in ('add','mul'):
        xs=[affine(x,r) for x in a]
        if op=='add':return tuple(sum(v[i] for v in xs) for i in range(r+2))
        non=[v for v in xs if any(v[1:])];k=prod(v[0] for v in xs if not any(v[1:]))
        if len(non)>1:raise ValueError('nonlinear')
        return tuple(k*x for x in non[0]) if non else affine(k,r)
    if op=='exact' and type(a[1])==int and a[1]!=0:
        v=affine(a[0],r)
        if all(x%a[1]==0 for x in v):return tuple(x//a[1] for x in v)
    raise ValueError('partial or nonlinear')

def dimension(g):
    if isinstance(g,View):
        d=dimension(g.graph)
        if d is None or type(g.stride)!=int or g.stride<1:return None
        for t in reversed(g.transforms):
            if t in ('sum','difference'):d+=1
            elif t.startswith('binomial:'):pass
            else:return None
        return d
    if not isinstance(g,Graph):return None
    ar={}
    def bind(s,r):
        if s in ar and ar[s]!=r:raise ValueError('inconsistent arity')
        ar[s]=r
    try:
        for s,x,w in g.seeds:
            if type(w)!=int or w<0 or any(type(v)!=int for v in x):return None
            bind(s,len(x))
        for e in g.edges:bind(e.target,len(e.registers))
        if any(e.source not in ar for e in g.edges) or any(s not in ar for s,_ in g.observations):return None
        for e in g.edges:
            if e.bounds is not None or e.guard!=1 or type(e.weight)!=int or e.weight<0:return None
            for x in e.registers:affine(x,ar[e.source])
        if len(dict(g.observations))!=len(g.observations):return None
        for s,o in g.observations:affine(o,ar[s])
        return max(1,sum(r+2 for r in ar.values())*max((e.delay for e in g.edges),default=1))
    except (ValueError,TypeError,IndexError):return None

def certify(a,b,cap=128):
    if a==b:return {'status':'proved','method':'identical_ir','terms':0}
    d,e=dimension(a),dimension(b)
    if d is None or e is None or d+e>cap:return {'status':'unknown','reason':'outside_affine_fragment_or_budget'}
    try:x,y=a.terms(d+e),b.terms(d+e)
    except DOMAIN:return {'status':'unknown','reason':'execution_limit'}
    for i,(u,v) in enumerate(zip(x,y)):
        if u!=v:return {'status':'different','index':i,'left':u,'right':v}
    return {'status':'proved','method':'affine_moment_cayley_hamilton','dimensions':[d,e],'terms':d+e}
