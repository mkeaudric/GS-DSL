"""Stage 8.8, structural induction + affine semantic certificates."""
import argparse,json,time
from pathlib import Path
from collections import Counter
from gsdsl_stage7c import Graph,View
from gsdsl_stage7c2 import source,parse
from gsdsl_stage7d import Candidate,DOMAIN
from gsdsl_stage7e import structure
from gsdsl_stage6d import inverse
from outcome82 import candkey
from stage87 import run as run87,completed,Policy,OutcomePolicy,DEFAULT_MODEL,CONFIG
from structural88 import infer_lattice,infer_additive
from semantic88 import certify,dimension

def discover(a,h=10,inc=None,compose=True):
    a=tuple(a);m=len(a);out={};stats=Counter();times={}
    if m<15 or max(x.bit_length() for x in a)>128:return [],dict(stats),times
    def push(g,f,path=()):
        try:
            if isinstance(g,View):
                if not completed(g,m+h):stats['exhausted']+=1;return
                g=View(g.graph,path+g.transforms,g.stride)
            elif path:g=View(g,path)
            text=source(g);v=tuple(parse(text).terms(m+h))
            if len(v)!=m+h or v[:m]!=a:return
            c=Candidate(text,v[m:],f,path)
            row=dict(program=text,prediction=list(v[m:]),family='88:'+f,path=list(path),bits=structure(text)[1],source_bits=c.bits)
            out[text]=row;stats['verified_programs']+=1
        except DOMAIN:stats['rejected']+=1
    for f,fn in [('lattice',infer_lattice),('additive',infer_additive)]:
        t=time.perf_counter()
        for g,k in fn(a,stats):push(g,k)
        times[f]=time.perf_counter()-t
    # Bounded typed root composition, reuse the new structural leaves. No
    # unrestricted graph grammar search or new syntax.
    if compose and inc is None and not out:
        t=time.perf_counter();latent=[]
        for p in ('sum','difference','binomial:1','jump:2','euler'):
            try:
                b=inverse(a,p)
                if b is not None and b!=a and max(x.bit_length() for x in b)<=128:latent.append((sum(x.bit_length() for x in b),p,b))
            except DOMAIN:pass
        for _,p,b in sorted(latent)[:2]:
            stats['composed_nodes']+=1
            for fn in (infer_lattice,infer_additive):
                for g,k in fn(b,stats):push(g,k,(p,))
        times['compose']=time.perf_counter()-t
    return sorted(out.values(),key=candkey),dict(stats),times

def audit(cs,cap=32):
    # Exact semantic merge only after certificate; no finite horizon equivalence assumption.
    groups={};checks=merges=0
    for c in sorted({c['program']:c for c in cs}.values(),key=candkey)[:cap]:
        try:g=parse(c['program'])
        except DOMAIN:continue
        if dimension(g) is None:continue
        k=tuple(c['prediction']);reps=groups.setdefault(k,[]);found=False
        for h in reps:
            checks+=1
            if certify(g,h)['status']=='proved':merges+=1;found=True;break
        if not found:reps.append(g)
    return dict(checks=checks,proved_merges=merges,audited_cap=cap)

def augment(a,inc,old_candidates=(),compose=True):
    t=time.perf_counter();cs,s,tm=discover(a,inc=inc,compose=compose);new=cs[0] if cs else None
    union=list(old_candidates)+cs+([inc] if inc else []);sem=audit(union)
    return dict(top=inc or new,new_top=new,candidates=cs,stats=s,semantic=sem,lane_seconds=tm,extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg):
    t=time.perf_counter();z=run87(a,prior,model,cfg);old=time.perf_counter()-t
    v=augment(a,z['top'],z['union']);v.update(old_top=z['top'],old_predictions=[c['prediction'] for c in z['union']],old_seconds=old,seconds=time.perf_counter()-t)
    return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--new-only',action='store_true');p.add_argument('--save');a=p.parse_args()
    z=augment(a.sequence,None) if a.new_only else run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config']);print(json.dumps(z,indent=2))
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
