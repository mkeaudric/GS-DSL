"""Stage 8.9G: general integer finite linear models and bounded typed trees."""
from graph89g import integer_recurrence,lift,verify_certificate,tree_matches,tree_index,cycle_matches
from stage89x import run as previous, Policy, OutcomePolicy, DEFAULT_MODEL, CONFIG, Candidate, structure, candkey, DOMAIN
from gsdsl_stage7c2 import source,parse
import time,json,argparse

def discover(a,h=10,tree_cap=512,max_variants=8,tree4_cap=4096):
    a=tuple(a);out=[];stats={}
    if not 15<=len(a)<=128 or max(abs(x).bit_length() for x in a)>512:return out,stats
    def accept(g,f,cert=None):
        try:
            text=source(g)
            v=parse(text).terms(len(a)+h)
            if tuple(v[:len(a)])!=a or len(v)!=len(a)+h:return
            c=Candidate(text,tuple(v[len(a):]),f,())
            row=dict(program=text,prediction=v[len(a):],family='89g:'+f,path=[],bits=structure(text)[1],source_bits=c.bits)
            if cert:
                if not verify_certificate(text,cert):return
                row['certificate']=cert
            out.append(row)
        except DOMAIN:return
    rec=integer_recurrence(a)
    if rec:
        g,cert=lift(rec);accept(g,'integer_linear',cert)
    if a[0]>0 and min(a)>=0 and all(x%a[0]==0 for x in a):
        normalized=tuple(x//a[0] for x in a)
        matches,stats=tree_matches(normalized,h,tree_cap,max_variants)
        for pred,spec in matches:accept(spec.graph(a[0]),'typed_tree_'+str(spec.types))
        if not out or tree_cap is None:
            matches,more=cycle_matches(normalized,4,h,tree4_cap if tree_cap is not None else None,max_variants)
            stats.update({'tree4_'+k:v for k,v in more.items()})
            for pred,spec in matches:accept(spec.graph(a[0]),'typed_tree_4')
    return sorted(out,key=candkey),stats

def augment(a,inc):
    t=time.perf_counter();cs,s=discover(a)
    new=cs[0] if cs else None
    return dict(top=inc or new,new_top=new,candidates=cs,stats=s,extra_seconds=time.perf_counter()-t)

def run(a,prior,model,cfg):
    z=previous(a,prior,model,cfg);v=augment(a,z['top'])
    v.update(old_top=z['top'],old_predictions=z['old_predictions']+[c['prediction'] for c in z['candidates']],old_seconds=z['seconds'],seconds=z['seconds']+v['extra_seconds'])
    return v

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('a',type=int,nargs='+');p.add_argument('--new-only',action='store_true');p.add_argument('--exhaustive',action='store_true');p.add_argument('--tree4-cap',type=int,default=4096)
    args=p.parse_args()
    if args.exhaustive:
        cs,s=discover(args.a,tree_cap=None,max_variants=None);print(json.dumps(dict(candidates=cs,stats=s),indent=2))
    elif args.new_only:
        cs,s=discover(args.a,tree4_cap=args.tree4_cap);print(json.dumps(dict(candidates=cs,stats=s),indent=2))
    else:print(json.dumps(run(args.a,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config']),indent=2))
