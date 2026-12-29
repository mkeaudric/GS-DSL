"""Stage 8.5 — identifiability-aware synthesis, unchanged GS-DSL grammar."""
import argparse,json,time
from pathlib import Path
from collections import defaultdict
from stage84 import ReservedAllocator,Policy,OutcomePolicy,DEFAULT_MODEL,CONFIG
from allocation83 import result
from outcome82 import prepare,action,ExactBackend,latent_candidates,candkey
from latent84 import composed
from gsdsl_stage7c2 import parse
from gsdsl_stage7d import DOMAIN
from version85 import space,choose

def collect(a,prior,model,cfg,nodes=4,reserve=3):
    """Same search schedule as 8.4; preserve alternative source programs.
    Existing incumbent is computed with identical deterministic ranking."""
    a=tuple(a);pre=prepare(a,prior);backend=ExactBackend();latent_candidates.cache_clear()
    al=ReservedAllocator(pre,model,min_fast=reserve,**cfg).run(lambda j,l:action(pre,j,l,10,backend,preserve=True))
    base=result(pre,al.acts,al.keys)
    cs=[c for ar in al.acts for c in ar['candidates']]
    if not base['top']:cs,_=composed(a,nodes=nodes,preserve=True)
    incumbent=base['top'] or min(cs,key=candkey,default=None)
    return incumbent,cs

def extend_candidate(c,a):
    """Only accept a shorter-prefix hypothesis after exact full-prefix validation."""
    a=tuple(a)
    try:
        v=tuple(parse(c['program']).terms(len(a)+10))
        if v[:len(a)]==a:return dict(c,prediction=list(v[len(a):]))
    except DOMAIN:pass
    return None

def run(a,prior,model,cfg,nodes=4,reserve=3,folds=True,aliases=True,audit_cap=24,policy="final"):
    a=tuple(a);start=time.perf_counter();inc,cs=collect(a,prior,model,cfg,nodes,reserve)
    baseline_seconds=time.perf_counter()-start
    # Existing solver's candidate set, including all identical-forecast aliases.
    original={tuple(c['prediction']) for c in cs}
    support=defaultdict(set);fold_stats=[];added_alias=0
    # Bounded second latent search for weak/ambiguous cases.
    if aliases and len(original)!=1:
        extra,_=composed(a,nodes=min(nodes,2),preserve=True,alias_limit=2)
        before={c['program'] for c in cs};added_alias=len({c['program'] for c in extra}-before);cs+=extra
    distinct={tuple(c['prediction']) for c in cs}
    # Fold hypotheses must be independently synthesized from strictly shorter prefixes,
    # then survive the remaining observed values. They can expand the version space.
    offsets=(3,5) if len(distinct)>1 else (3,) if not distinct else ()
    if folds:
        for offset in offsets:
            m=len(a)-offset
            if m<9:continue
            _,short=collect(a[:m],prior,model,cfg,nodes=min(nodes,2),reserve=reserve)
            valid=[]
            for c in short:
                new=extend_candidate(c,a)
                if new is not None:
                    valid.append(new);support[tuple(new['prediction'])].add(m)
            cs+=valid
            fold_stats.append(dict(prefix=m,programs=len({c['program'] for c in short}),
                surviving_programs=len({c['program'] for c in valid}),
                surviving_groups=len({tuple(c['prediction']) for c in valid})))
    if policy=="pilot":
        from version85_pilot import space as make_space,choose as select
    elif policy=="final":make_space,select=space,choose
    else:raise ValueError(policy)
    vs=make_space(a,cs,support,audit_cap=audit_cap)
    selection=select(vs,inc)
    initial_predictions=sorted(original)
    return dict(**selection,baseline=inc,baseline_predictions=[list(p) for p in initial_predictions],
        version_space=vs,fold_stats=fold_stats,alias_programs_added=added_alias,
        baseline_seconds=baseline_seconds,seconds=time.perf_counter()-start)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',nargs='+',type=int)
    p.add_argument('--save');p.add_argument('--no-folds',action='store_true');p.add_argument('--no-aliases',action='store_true');p.add_argument('--audit-cap',type=int,default=24);p.add_argument('--policy',choices=('pilot','final'),default='final')
    a=p.parse_args();z=run(a.sequence,Policy(DEFAULT_MODEL),OutcomePolicy(),json.loads(CONFIG.read_text())['config'],
        folds=not a.no_folds,aliases=not a.no_aliases,audit_cap=a.audit_cap,policy=a.policy)
    print(json.dumps(z,indent=2))
    if a.save and z['top']:Path(a.save).write_text(z['top']['program'])
if __name__=='__main__':main()
