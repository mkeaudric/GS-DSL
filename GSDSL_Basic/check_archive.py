"""Audit frozen historical predictions. No search, fitting or forecast generation."""
from collections import Counter, defaultdict
from pathlib import Path
from hashlib import sha256
import json, sys
base=Path(__file__).resolve().parent
archive=base/'archive'/'Stage10E'/'evidence'/'predictions.jsonl'
reference=json.loads((base/'evidence'/'metrics.json').read_text())
def require(ok,label):
    if not ok:raise ValueError(label)
def read_snapshot(p):
    require(sha256(p.read_bytes()).hexdigest()=='77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e','Unexpected snapshot bytes')
    data={}
    for line in p.read_text().splitlines():
        key,*vals=line.split(',')
        key=key.strip()
        require(key not in data,key)
        data[key]=tuple(int(i) for i in vals if i.strip())
    require(len(data)==10000,'snapshot')
    return data
def ceiling(rows,m,h):
    groups=defaultdict(Counter)
    for row in rows:
        require(len(row)>=m+h,'short row')
        groups[row[:m]][row[m:m+h]]+=1
    return dict(groups=len(groups),conflicts=sum(len(c)>1 for c in groups.values()),
                ceiling=sum(max(c.values()) for c in groups.values()))
def audit(snapshot):
    data=read_snapshot(snapshot)
    require(sha256(archive.read_bytes()).hexdigest()==reference['predictions_sha256'],'archive')
    pred={15:{},25:{}}
    for line in archive.read_text().splitlines():
        d=json.loads(line)
        m,k=d['input'],d['id']
        require(k in data and k not in pred[m],k)
        pred[m][k]=d
    require(len(pred[15])==7008 and pred[15].keys()==pred[25].keys(),'split')
    result={}
    for m in [15,25]:
        ids=pred[m]
        stats={h:ceiling([data[k] for k in ids],m,h) for h in (1,10)}
        full=ceiling(data.values(),m,10)
        require((full['conflicts'],full['ceiling'])=={15:(209,9681),25:(52,9933)}[m],'full collisions')
        one=ten=first=0
        for k,d in ids.items():
            row=data[k]
            one+=d['next1']==row[m]
            block=d['block'] or []
            require(len(block) in (0,10),k)
            ten+=tuple(block)==row[m:m+10]
            first+=block[:1]==[row[m]]
        ref=reference[str(m)]['all']
        require([one,ten,first]==[ref[x] for x in ['one','ten','block_first']],'archived rates')
        result[m]=dict(hits1=one,hits10=ten,block_first=first,subset=stats,full_block_bound=full)
    return result
if __name__=='__main__':
    if len(sys.argv)!=2:sys.exit('Usage: python check_archive.py PATH_TO_OEIS_easy.txt')
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
