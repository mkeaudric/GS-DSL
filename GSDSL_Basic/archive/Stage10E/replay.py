from common import *
def main():
    a=args();parse=parser(a);d,p,arch,r=inputs(a);b=records(HERE/'programs10b.jsonl')
    c=Counter()
    with (a.out/'legacy.tmp').open('w',encoding='utf8',newline='\n') as fp:
        for k,x in p.items():
            i,n=k
            if k in arch:tag,src='10D',arch[k]['source']
            elif x['action']=='program':continue
            elif k in b:tag,src='10B',b[k]['source']
            elif r[k].get('program') and x['block']==r[k]['prediction']:tag,src='9F',r[k]['program']
            else:continue
            y=replay(parse,src,d[i][:n],x['block'])
            c[tag,len(y.get('future',[]))]+=1
            write(fp,dict(id=i,input=n,origin=tag,**y))
    (a.out/'legacy.tmp').replace(a.out/'legacy.jsonl')
    print(c)
if __name__=='__main__':main()
