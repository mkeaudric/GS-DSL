"""Exact integer path moments and periodic production rules."""
from stage89 import run as previous, Policy, OutcomePolicy, DEFAULT_MODEL, CONFIG, Candidate, structure, candkey, DOMAIN
from gsdsl_stage7c import Graph, Edge, E, V, add, mul
from gsdsl_stage7c2 import source,parse
import json,time,argparse

def fit(y,x,periods=(1,2,3,4,5,6),cycle_index=False):
    # Newton basis on local phase index. Reserve >=2 extra checks per phase.
    for p in periods:
        if len(y)<3*p:break
        rules=[]
        for j in range(p):
            v=y[j::p]
            b=v[1]-v[0]
            c=v[2]-2*v[1]+v[0]
            if min(v[0],b,c)<0 or len(v)<3+int(bool(b or c))+int(bool(c)):break
            if any(t!=v[0]+i*b+c*i*(i-1)//2 for i,t in enumerate(v)):break
            z=x if p==1 or cycle_index else E('floor',x,p)
            r=v[0]
            if b:r=add(r,mul(b,z))
            if c:r=add(r,mul(c,E('floor',mul(z,add(z,-1)),2)))
            rules.append(r)
        if len(rules)==p:return rules

def jacobi(a):
    # Strip first-return decomposition F=1/(1-alpha*t-beta*t^2*G).
    f=list(a)
    d=[];w=[]
    while len(f)>1:
        if f[0]!=1 or f[1]<0:return
        d.append(f[1])
        if len(f)==2:break
        u=[1]
        for j in range(1,len(f)):
            u.append(-sum(f[k]*u[j-k] for k in range(1,j+1)))
        b=-u[2]
        if b<=0 or any(t%b for t in u[2:]):return
        w.append(b)
        f=[-t//b for t in u[2:]]
    return d,w

def paths(a):
    if a[0]!=1 or min(a)<0:return
    v=jacobi(a)
    if not v:return
    x=V(0)
    def weight(y,z):
        rs=fit(y,z,(1,2))
        if not rs:
            tail=fit(y[1:],add(z,-1),(1,))
            if not tail:return
            return add(mul(E('eq',z,0),y[0]),mul(E('le',1,z),tail[0]))
        if len(rs)==1:return rs[0]
        return add(*(mul(E('eq',E('mod',z,2),j),r) for j,r in enumerate(rs)))
    d=weight(v[0],x);w=weight(v[1],add(x,-1))
    if d is None or w is None:return
    return Graph((('H',(0,),1),),(Edge('H','H',(add(x,1),)),Edge('H','H',(x,),d),
        Edge('H','H',(add(x,-1),),w,guard=E('le',1,x))),(('H',E('eq',x,0)),))

def productions(a):
    # A phase advances one step, its register counts complete cycles.
    # Persistent terminal state T integrates the emitted population.
    x=V(0)
    for mode in ('birth','product'):
        if mode=='birth':y=[b-c for c,b in zip(a,a[1:])]
        else:
            if min(a)<=0 or any(b%c for c,b in zip(a,a[1:])):continue
            y=[b//c for c,b in zip(a,a[1:])]
        if min(y)<0:continue
        rs=fit(y,x,cycle_index=True)
        if not rs:continue
        edges=[];obs=[];birth=mode=='birth'
        for j,r in enumerate(rs):
            s='P'+str(j);k=(j+1)%len(rs)
            obs.append((s,a[0] if birth else 1))
            edges.append(Edge(s,'P'+str(k),(x if k else add(x,1),),1 if birth else r))
            if birth:edges.append(Edge(s,'T',(),r))
        if birth:edges.append(Edge('T','T'));obs.append(('T',1))
        yield mode,Graph((('P0',(0,),1 if birth else a[0]),),tuple(edges),tuple(obs))

def discover(a,h=10):
    a=list(a);out=[]
    if not 15<=len(a)<=128 or max(abs(t).bit_length() for t in a)>512:return []
    g=paths(a)
    for f,g in list(productions(a))+([('jacobi',g)] if g else []):
        try:
            s=source(g);v=parse(s).terms(len(a)+h)
            if v[:len(a)]!=a or len(v)!=len(a)+h:continue
            c=Candidate(s,tuple(v[len(a):]),f,())
            out.append(dict(program=s,prediction=v[len(a):],family='89x:'+f,path=[],bits=structure(s)[1],source_bits=c.bits))
        except DOMAIN:continue
    return sorted(out,key=candkey)

def augment(a,inc):
    t=time.perf_counter();cs=discover(a)
    new=cs[0] if cs else None
    return dict(top=inc or new,new_top=new,candidates=cs,extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg):
    z=previous(a,prior,model,cfg)
    v=augment(a,z['top'])
    v.update(old_top=z['top'],old_predictions=z['old_predictions']+[c['prediction'] for c in z['candidates']],old_seconds=z['seconds'],seconds=z['seconds']+v['extra_seconds'])
    return v

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('a',type=int,nargs='+');p.add_argument('--new-only',action='store_true')
    args=p.parse_args()
    print(json.dumps(augment(args.a,None) if args.new_only else run(args.a,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config']),indent=2))
