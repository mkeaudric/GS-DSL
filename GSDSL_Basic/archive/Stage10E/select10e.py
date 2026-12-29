from common import *
from synthesis import propose
EXPECTED='fe55db70ff9b07e75b1f9086fb7db9f7eb4df989ce9a2b554fa9a7c1cc60b51c'
def select(parse,prefix,one,block):
    h=propose(prefix)
    if not h:return dict(next1=one,block=block,action='retain')
    f,p,src=h;n=len(prefix)
    try:trace=list(parse(src).terms(n+10))
    except (ValueError,ArithmeticError) as exc:
        return dict(next1=one,block=block,action='limit',attempt=f,reason=str(exc))
    check(trace[:n]==list(prefix),'prefix')
    y=trace[n:]
    return dict(next1=y[0],block=y,action='synthesis',family=f,parameters=p,source=src)

def main():
    a=args();parse=parser(a);d,pred,_,_=inputs(a);c=Counter()
    with (a.out/'predictions.tmp').open('w',encoding='utf8',newline='\n') as fp:
        for (i,n),x in pred.items():
            row=select(parse,d[i][:n],x['next1'],x['block'])
            write(fp,dict(id=i,input=n,**row));c[row.get('family',row['action'])]+=1
    path=a.out/'predictions.jsonl'
    (a.out/'predictions.tmp').replace(path)
    print(c,sha(path),flush=True)
    check(sha(path)==EXPECTED,'prior run checksum')
    with (a.out/'extended.tmp').open('w',encoding='utf8',newline='\n') as fp:
        for (i,n),x in records(path).items():
            if x['action']!='synthesis':continue
            y=replay(parse,x['source'],d[i][:n],x['block'])
            check('future' in y,'unstable trace')
            write(fp,dict(id=i,input=n,origin='10E',**y))
    (a.out/'extended.tmp').replace(a.out/'extended.jsonl')
if __name__=='__main__':main()
