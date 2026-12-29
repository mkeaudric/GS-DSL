"""Stage 8.8 Extended: radix induction + polynomial moment audit.
Grammar and incumbent-preserving ranking remain unchanged."""
import argparse,json,time
from pathlib import Path
from collections import Counter
from gsdsl_stage7c2 import parse,source
from gsdsl_stage7d import Candidate,DOMAIN
from gsdsl_stage7e import structure
from stage87 import completed
from stage88 import run as run88,Policy,OutcomePolicy,DEFAULT_MODEL,CONFIG
from outcome82 import candkey
from radix88x import infer
from automaton88x import infer as infer_automaton, infer_hidden
from polynomial88x import certify,dimension

def discover(a,h=10):
    a=tuple(a);m=len(a);stats=Counter();out={}
    for g,f,cs,off in infer(a,stats)+infer_automaton(a,stats)+infer_hidden(a,stats):
        try:
            if not completed(g,m+h):stats['exhausted']+=1;continue
            text=source(g);v=tuple(parse(text).terms(m+h))
            if len(v)!=m+h or v[:m]!=a:continue
            c=Candidate(text,v[m:],f,());row=dict(program=text,prediction=list(v[m:]),family='88x:'+f,path=[],bits=structure(text)[1],source_bits=c.bits,coefficients=cs,offset=off)
            out[text]=row;stats['verified']+=1
        except DOMAIN:stats['rejected']+=1
    return sorted(out.values(),key=candkey),dict(stats)

def audit(cs,cap=32):
    groups={};checks=merges=0
    for c in sorted({c['program']:c for c in cs}.values(),key=candkey)[:cap]:
        try:g=parse(c['program'])
        except DOMAIN:continue
        if dimension(g) is None:continue
        reps=groups.setdefault(tuple(c['prediction']),[])
        for t in reps:
            checks+=1
            if certify(g,t)['status']=='proved':merges+=1;break
        else:reps.append(g)
    return dict(checks=checks,proved_merges=merges)

def augment(a,inc,old_candidates=()):
    t=time.perf_counter();cs,s=discover(a);new=cs[0] if cs else None
    return dict(top=inc or new,new_top=new,candidates=cs,stats=s,semantic=audit(list(old_candidates)+cs+([inc] if inc else [])),extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg):
    t=time.perf_counter();z=run88(a,prior,model,cfg);oldtime=time.perf_counter()-t
    v=augment(a,z['top'],z['candidates']);v.update(old_top=z['top'],old_predictions=z['old_predictions']+[c['prediction'] for c in z['candidates']],old_seconds=oldtime,seconds=time.perf_counter()-t);return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int);p.add_argument('--new-only',action='store_true');p.add_argument('--save');a=p.parse_args()
    z=augment(a.sequence,None) if a.new_only else run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config']);print(json.dumps(z,indent=2))
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
