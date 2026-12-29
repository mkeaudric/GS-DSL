"""Replay Stage 10A and score all policies with identical denominators."""
import json,argparse,sys
from pathlib import Path
from collections import Counter,defaultdict
from corpus import HERE,load,read,check,sha
from rank import select
from export_gs import source
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('pkg',type=Path);ap.add_argument('run',type=Path)
    ap.add_argument('--out',type=Path,default=Path('replay'))
    args=ap.parse_args();pkg=args.pkg;out=args.out
    rows,data,dev,test=load(pkg,args.run)
    sys.path.insert(0,str((pkg/'experiments'/'engine').resolve()))
    from gsdsl_stage7c2 import parse
    ref=read(HERE/'metrics10a.json')['held_out_from_ranker'];ranker=read(HERE/'model.json')
    pool={}
    for y in map(json.loads,(out/'recovered.jsonl').read_text().splitlines()):
        key=y['id'],y['input']
        check(key not in pool and len(y['forecast'])==10 and all(type(v)==int for v in y['forecast']),'invalid forecast')
        pool[key]=y
    check(set(pool)=={k for k,x in rows.items() if k[0] in test and x['status']=='abstain'},'recovery scope')
    report={'ids_per_prefix':len(test),'train_ids':len(dev),'aliases_omitted':272,
        'forecasts_sha256':sha(out/'recovered.jsonl'),'results_sha256':sha(args.run/'results.jsonl'),
        'source_files':{p.name:sha(p) for p in (HERE/'model.json',HERE/'numeric_model.json')}}
    with (out/'programs.jsonl').open('w',encoding='utf8',newline='\n') as prog:
        for n in (15,25):
            summaries=defaultdict(Counter);status=Counter()
            def record(label,p,t):
                c=summaries[label];c['count']+=1;c['answered']+=p is not None
                c['next1']+=p is not None and p[0]==t[0]
                c['next10']+=p==t
            for i in sorted(test):
                x=rows[i,n];a=data[i][:n];t=x['truth'];status[x['status']]+=1
                old=select(a,x.get('retrieved_forecasts',[]),x['prediction'],ranker)
                record('10A',old,t)
                ns=old;sel=old;full=old;no_cf=old;gs=old
                if (i,n) in pool:
                    check(old is None and x['status']=='abstain','attempt to overwrite')
                    y=pool[i,n];full=y['forecast']
                    record('new',full,t);record('last', [a[-1]]*10,t)
                    if y['route']=='structure':
                        ns=sel=full
                        rule=y['rule']
                        family=rule[2][0] if rule[0]=='template' else rule[0]
                        record('structural_new',full,t);record('rule_'+family,full,t)
                        if family!='sqrt_cf':no_cf=full
                        src=source(a,rule)
                        if src:
                            check(list(parse(src).terms(n+10))==list(a)+full,'source replay '+i)
                            prog.write(json.dumps(dict(id=i,input=n,source=src))+'\n')
                            gs=full;record('compiled_new',full,t)
                    else:
                        check(y['route']=='numeric','unknown route')
                        no_cf=full;record('numeric_new',full,t)
                        if y['first_score']>=0.5:
                            sel=full;record('numeric_selective',full,t)
                for label,p in [('compiled',gs),('structural',ns),('selective',sel),('full',full),('full_minus_cf',no_cf)]:
                    check(old is None or old==p,'changed old answer')
                    record(label,p,t)
            for key in ['answered','next1','next10']:
                check(summaries['10A'][key]==ref[str(n)][key+('_10A' if key!='answered' else '')],'baseline mismatch')
            for label,c in summaries.items():
                for k in ('answered','next1','next10'):
                    c[k+'_pct']=round(100*c[k]/c['count'],5)
            report[str(n)]={'status':dict(status),'scores':dict(summaries)}
            for k in ('10A','compiled','structural','selective','full','new','rule_sqrt_cf','numeric_new','full_minus_cf'):
                print(n,k,dict(summaries.get(k,{})))
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
