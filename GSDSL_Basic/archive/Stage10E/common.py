import sys,json,time
from pathlib import Path
from collections import Counter,defaultdict
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'Stage10D'))
from run import prepare,records,check,sha
def args():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('package',type=Path)
    p.add_argument('run',type=Path)
    p.add_argument('--out',type=Path,default=Path('replay10E'))
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    return a
def inputs(a):
    d,old=prepare(a)
    p=records(HERE/'Stage10D/evidence/predictions.jsonl')
    check(p.keys()==old.keys(),'scope')
    return d,p,records(HERE/'Stage10D/evidence/programs.jsonl'),records(a.run/'results.jsonl')
def parser(a):
    sys.path.insert(0,str(a.package/'experiments/engine'))
    from gsdsl_stage7c2 import parse
    return parse
def write(fp,x):
    fp.write(json.dumps(x,separators=(',',':'))+'\n')
def replay(parse,src,prefix,forecast):
    n=len(prefix);errors={}
    try:model=parse(src)
    except (ValueError,ArithmeticError,SyntaxError,RecursionError) as e:return dict(error=str(e)[:90])
    for h in (30,20,10):
        try:t=list(model.terms(n+h))
        except (ValueError,ArithmeticError,RecursionError,IndexError) as e:
            errors[str(h)]=str(e)[:80];continue
        if t[:n]!=list(prefix) or t[n:n+10]!=forecast:return dict(error='mismatch')
        return dict(future=t[n:],limits=errors)
    return dict(error='execution',limits=errors)
