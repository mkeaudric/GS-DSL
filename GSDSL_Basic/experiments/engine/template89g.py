"""Exhaustive finite source-template search using the existing parser.

Placeholders are @NAME@, domains contain literal finite replacement choices.
No eval, no executable Python, and no OEIS metadata enters this search.
"""
import re,json,argparse,itertools,math,time
from pathlib import Path
from gsdsl_stage7c2 import parse
from gsdsl_stage7d import DOMAIN
PAT=re.compile(r'@([A-Za-z_][A-Za-z_0-9]*)@')

def synthesize(prefix,template,domains,h=10,cap=None):
    prefix=list(prefix);names=sorted(set(PAT.findall(template)))
    if set(names)!=set(domains):raise ValueError('domains must match all placeholders')
    if any(not isinstance(domains[n],(list,tuple)) or not domains[n] for n in names):raise ValueError('nonempty finite domains required')
    if cap is not None and cap<0:raise ValueError('negative cap')
    total=math.prod(len(domains[n]) for n in names);attempted=0;rejected=0;results=[]
    for values in itertools.product(*(domains[n] for n in names)):
        if cap is not None and attempted>=cap:break
        attempted+=1;params=dict(zip(names,values))
        src=PAT.sub(lambda m:str(params[m.group(1)]),template)
        try:
            g=parse(src);v=g.terms(len(prefix))
            if v!=prefix:continue
            forecast=g.terms(len(prefix)+h)
            if forecast[:len(prefix)]!=prefix or len(forecast)!=len(prefix)+h:continue
            results.append(dict(parameters=params,program=src,prediction=forecast[len(prefix):]))
        except (SyntaxError,KeyError,TypeError,IndexError,*DOMAIN):
            rejected+=1
    return dict(total=total,attempted=attempted,resource_or_parse_rejections=rejected,exhausted=attempted==total,candidates=results)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('spec');p.add_argument('prefix',type=int,nargs='+');p.add_argument('--cap',type=int)
    a=p.parse_args();spec=json.loads(Path(a.spec).read_text());print(json.dumps(synthesize(a.prefix,spec['template'],spec['domains'],cap=a.cap),indent=2))
