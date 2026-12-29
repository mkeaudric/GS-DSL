"""Stage 8.9. Incumbent preservation; exact finite fit and positive realization certificates."""
import argparse,json,time
from pathlib import Path
from collections import Counter
from gsdsl_stage7c2 import source,parse
from gsdsl_stage7d import Candidate,DOMAIN
from gsdsl_stage7e import structure
from outcome82 import candkey
from stage88x import run as run88x,Policy,OutcomePolicy,DEFAULT_MODEL,CONFIG
from graph89 import infer,minimize


def discover(a,h=10):
    a=tuple(a);m=len(a);stats=Counter();out={}
    for g,f,r in infer(a,stats):
        try:
            if r:
                old=len(g.observations);g=minimize(g);stats['merged_states']+=old-len(g.observations)
            text=source(g);v=tuple(parse(text).terms(m+h))
            if len(v)!=m+h or v[:m]!=a:continue
            c=Candidate(text,v[m:],f,());row=dict(program=text,prediction=list(v[m:]),family='89:'+f,path=[],bits=structure(text)[1],source_bits=c.bits)
            if r:
                d=len(g.observations);bound=d+r.order
                if g.terms(bound)!=r.terms(bound):stats['certificate_rejected']+=1;continue
                rank=r.minimal_linear_dimension()
                row['certificate']=dict(method='Cayley-Hamilton',hankel_rank=rank,recurrence_order=r.order,graph_dimension=d,terms=bound,minimal_linear_dimension_attained=(rank==d),recurrence=[list(p) for p in r.polys],initial=list(r.initial))
            out[text]=row;stats['verified_'+f]+=1
        except DOMAIN:stats['rejected']+=1
    return sorted(out.values(),key=candkey),dict(stats)

def augment(a,inc):
    t=time.perf_counter();cs,s=discover(a);new=cs[0] if cs else None
    return dict(top=inc or new,new_top=new,candidates=cs,stats=s,semantic={'checks':0,'proved_merges':0},extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg):
    t=time.perf_counter();z=run88x(a,prior,model,cfg);oldtime=time.perf_counter()-t
    v=augment(a,z['top']);v.update(old_top=z['top'],old_predictions=z['old_predictions']+[c['prediction'] for c in z['candidates']],old_seconds=oldtime,seconds=time.perf_counter()-t);return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--new-only',action='store_true');p.add_argument('--save');a=p.parse_args();z=augment(a.sequence,None) if a.new_only else run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config']);print(json.dumps(z,indent=2))
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
