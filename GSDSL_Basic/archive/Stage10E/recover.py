from common import *
from compiler import compile_rule
def main():
    a=args();parse=parser(a);d,p,arch,_=inputs(a)
    count=Counter()
    with (a.out/'recovered.tmp').open('w',encoding='utf8',newline='\n') as fp:
        for key,r in p.items():
            if r['action']!='program' or key in arch:continue
            i,n=key;prefix=d[i][:n];f=r['family']
            src=compile_rule(prefix,r['rule'])
            y=replay(parse,src,prefix,r['block']) if src else {'error':'unsupported'}
            count[y.get('error','ok'),f]+=1
            if 'error' in y:print(i,n,f,y,flush=True)
            write(fp,dict(id=i,input=n,origin='10E-replay',source=src,**y))
    (a.out/'recovered.tmp').replace(a.out/'recovered.jsonl')
    print(sum(v for (e,f),v in count.items() if e=='ok'),{k:v for k,v in count.items() if k[0]!='ok'})
if __name__=='__main__':main()
