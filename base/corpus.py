from pathlib import Path
from hashlib import sha256
import json
from collections import Counter
HERE=Path(__file__).resolve().parent
def check(ok, msg):
    if not ok: raise ValueError(msg)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return sha256(p.read_bytes()).hexdigest()
def load(pkg,run):
    metrics=read(HERE/'metrics10a.json')
    man=read(run/'manifest.json')
    path=pkg/'OEIS_easy.txt'
    check(sha(path)==man['dataset_sha256']=='77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e','dataset')
    check(sha(run/'results.jsonl')==metrics['results_sha256'],'wrong results file')
    exp=pkg/'experiments'/'engine'/'exposure9f.json'
    check(sha(exp)==man['engine_files'][exp.name],'exposure')
    dev=set(read(exp)['known_development_ids'])
    data={}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if line.strip():
            i,s=line.split(None,1)
            data[i]=tuple(map(int,s.strip(', ').split(',')))
    seen={data[i][:15] for i in dev}
    test={i for i,a in data.items() if a[:15] not in seen}
    check((len(dev),len(test))==(2720,7008) and not dev&test,'split')
    rows={}
    for x in map(json.loads,(run/'results.jsonl').read_text().splitlines()):
        i,n=x['id'],x['input']
        check(i in data and n in (15,25) and (i,n) not in rows and data[i][n:n+10]==tuple(x['truth']),'invalid row')
        rows[i,n]=x
    check(len(rows)==20000 and Counter(x['status'] for x in rows.values())==dict(ok=11495,abstain=8352,timeout=151,error=2),'status')
    return rows,data,dev,test
