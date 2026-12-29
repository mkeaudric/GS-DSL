from pathlib import Path
import argparse,json,hashlib
from base.corpus import load,read,check
HERE=Path(__file__).resolve().parent
def args(description):
    p=argparse.ArgumentParser(description=description)
    p.add_argument('package',type=Path,help='9F package directory')
    p.add_argument('run',type=Path,help='9F log directory')
    p.add_argument('stageB',type=Path,help='Stage10B directory')
    p.add_argument('--out',type=Path,default=Path('out10c'))
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    return a
def grab(arg):
    rows,data,dev,test=load(arg.package,arg.run)
    folder=arg.stageB/'evidence'
    def get(name):
        path=folder/name
        return {(x['id'],x['input']):x for x in map(json.loads,path.read_text().splitlines())}
    B=get('recovered.jsonl')
    check(set(B)=={k for k,x in rows.items() if k[0] in test and x['status']=='abstain'},'recovery keys')
    changes={(x['id'],x['input']):x['new'] for x in map(json.loads,(arg.stageB/'switches10a.jsonl').read_text().splitlines())}
    return rows,data,dev,test,B,changes
