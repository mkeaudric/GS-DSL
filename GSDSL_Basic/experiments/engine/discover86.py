"""Grammar-guided synthesis over existing GS-DSL graph IR."""
from collections import Counter
from fractions import Fraction
from gsdsl_stage7c import Graph,Edge,E,V,N,add,mul,clock,View
from gsdsl_stage7c2 import source,parse
from gsdsl_stage7e import structure,norm
from gsdsl_stage7d import Candidate,DOMAIN,inverse_paths
from gsdsl_stage6d import forward
from outcome82 import candkey
from grammar86 import clock_bank,register_grammar,vector_bank,fit
from filters86 import predicates,graph as filter_graph
from structured86 import radix,convolution

def coordinates(a,r,kind):
    if kind=='lag':
        return tuple(tuple(a[i:i+r]) for i in range(len(a)-r+1))
    layers=[tuple(a)]
    for _ in range(r-1):
        layers.append(tuple(y-x for x,y in zip(layers[-1],layers[-1][1:])))
    return tuple(tuple(l[i] for l in layers) for i in range(len(a)-r+1))

def phase_graph(a):
    # Fit a separate affine function of index in each residue class.
    m=len(a)
    for q in range(2,min(8,m//3)+1):
        es=[]
        for j in range(q):
            ix=list(range(j,m,q));p=Fraction(a[ix[1]]-a[ix[0]],q);b=Fraction(a[ix[0]])-p*ix[0]
            if not all(p*i+b==a[i] for i in ix):break
            from math import lcm
            den=lcm(p.denominator,b.denominator)
            if den>32 or abs(p*den)>100000 or abs(b*den)>100000:break
            es.append(E('exact',add(mul(int(p*den),N),int(b*den)),den))
        if len(es)==q and len(set(es))>1:
            # Use one state per phase, not eager evaluation of nonintegral inactive branches.
            yield Graph((('P0',(),1),),tuple(Edge('P'+str(j),'P'+str((j+1)%q)) for j in range(q)),tuple(('P'+str(j),e) for j,e in enumerate(es)))

def discover(a,h=10,nodes=2,lanes=('clock','register','phase','filter','radix','convolution')):
    a=tuple(a);m=len(a);stats=Counter();out={}
    if m<10 or max(x.bit_length() for x in a)>2048:return [],dict(stats)
    def push(g,f,path,b):
        try:
            raw=tuple(g.terms(m+h))
            if raw[:m]!=b or len(raw)!=m+h:stats['execution_rejected']+=1;return
            if f=='filter' and not all(x<y for x,y in zip(raw,raw[1:])):stats['gap_exhausted']+=1;return
            gp=View(g,path) if path else g;text=source(gp);v=tuple(parse(text).terms(m+h))
            if v[:m]!=a or len(v)!=m+h:stats['execution_rejected']+=1;return
            cand=Candidate(text,v[m:],f,path);d=dict(program=text,prediction=list(cand.prediction),family='86:'+f,path=list(path),bits=structure(text)[1],source_bits=cand.bits)
            k=tuple(d['prediction']);old=out.get(k)
            if old is None or candkey(d)<candkey(old):out[k]=d
            stats['verified_programs']+=1;stats['verified_'+f]+=1
        except DOMAIN:stats['domain_rejected']+=1
    paths=list(inverse_paths(a,1));pairs=[paths[0]]+sorted(paths[1:],key=lambda pb:(sum(x.bit_length() for x in pb[1]),pb[0]))
    seen=set();count=0
    for path,b in pairs:
        if b in seen:continue
        seen.add(b);count+=1
        if count>nodes:break
        stats['nodes']+=1
        if 'clock' in lanes:
            bank,n=clock_bank(m);stats['clock_features']+=len(bank)
            for e in fit(bank,b,stats):push(clock(e),'clock',path,b)
        if 'phase' in lanes:
            for g in phase_graph(b):push(g,'phase',path,b)
        if 'register' in lanes:
            # Higher-order embeddings; all coordinates derived from observations.
            for r in (2,3,4):
                for kind in ('lag','difference'):
                    if m-r<8:continue
                    c=coordinates(b,r,kind);rows=[(x,n) for n,x in enumerate(c[:-1])];target=[x[-1] for x in c[1:]]
                    bank,n=vector_bank(register_grammar(r),rows);stats['register_features']+=len(bank)
                    update=tuple(V(j) for j in range(1,r)) if kind=='lag' else tuple(add(V(j),V(j+1)) for j in range(r-1))
                    for e in fit(bank,target,stats,cap=6,anchors=not path and r>=3):
                        g=Graph((('A',c[0],1),),(Edge('A','A',update+(e,)),),(('A',V(0)),))
                        push(g,kind+str(r),path,b)
        if 'radix' in lanes and not path:
            for g in radix(b,stats):push(g,'radix',path,b)
        if 'convolution' in lanes and not path:
            for g in convolution(b,stats):push(g,'convolution',path,b)
        if 'filter' in lanes and not path:
            for p in predicates(b,stats):push(filter_graph(b,p),'filter',path,b)
    return sorted(out.values(),key=candkey),dict(stats)
