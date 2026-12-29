"""Synthetic-only training and portable NumPy policy for bounded GS-DSL search."""
import math,random,json,argparse
from pathlib import Path
from collections import Counter
import numpy as np
from gsdsl_stage6d import forward,inverse,TRANSFORMS
from gsdsl_stage6e import catalog
from gsdsl_stage7b import ArithmeticRule
LANES=('fast','algebra','polynomial','random')
PATHS=((),)+catalog(2,True).paths

def base(r,n,lane):
    t=r.randrange(5)
    if lane=='random':return [r.randint(-500,500) for _ in range(n)]
    if lane=='fast':
        if t==0:
            m=r.randint(17,256);rule=ArithmeticRule('modrec',(r.randint(-2,2),r.randint(-4,4),r.randrange(m),m),(r.randrange(m),))
        elif t==1:rule=ArithmeticRule('digitrec',(r.choice(['digitsum','digitlen','firstdigit','popcount']),r.randint(2,16),r.choice([1,2]),r.randint(0,3)),(r.randint(1,20),))
        elif t==2:rule=ArithmeticRule('floor',(r.randint(-30,30),r.randint(-20,20),r.randint(2,30)))
        elif t==3:rule=ArithmeticRule('feature',(r.choice(['tau','sigma','phi','mobius','nthprime','popcount','sqrt','oddpart']),0,r.randint(1,3),r.choice([-2,-1,1,2]),r.randint(-5,5)))
        else:
            ds=[r.randint(-5,7) for _ in range(r.randint(2,5))];a=[r.randint(-20,20)]
            while len(a)<n:a.append(a[-1]+ds[(len(a)-1)%len(ds)])
            return a
        return rule.terms(n)
    if lane=='algebra':
        if t<3:
            s=r.randint(1,12);k=r.randint(1,5);p=r.randint(1,4)
            return [s*k**i*([math.comb(i+p,p),math.comb(2*i,i)//(i+1),math.factorial(i)][t]) for i in range(n)]
        k=r.randint(2,5);co=[r.randint(-3,3) for _ in range(k)];co[0]=r.choice([-2,-1,1,2]);a=[r.randint(-5,5) for _ in co]
        while len(a)<n:a.append(sum(x*y for x,y in zip(co,a[-k:])))
        return a
    k=r.choice([4,5]);c=r.randint(1,6);a=[1]*k
    while len(a)<n:
        v=a[-1]*a[-3]+c*a[-2]**2 if k==4 else a[-1]*a[-4]+c*a[-2]*a[-3]
        v,rem=divmod(v,a[-k]);
        if rem:raise ValueError('nonintegral')
        a.append(v)
    s=r.randint(1,24);q=r.randint(1,8)
    return [s*q**i*x for i,x in enumerate(a)]

def generate(seed,count,n=35,exclude=(),exclude_base=()):
    r=random.Random(seed);seen=set(exclude);seenbase=set(exclude_base);out=[]
    for lane in LANES:
        k=0;attempt=0
        while k<count:
            attempt+=1
            if attempt>count*300:raise RuntimeError(lane)
            try:
                b=tuple(base(r,n,lane));d=0 if lane=='random' else r.choices([0,1,2],[.35,.40,.25])[0];path=r.choice([p for p in PATHS if len(p)==d]);a=b;chain=[b]
                if b[:15] in seenbase:continue
                for t in reversed(path):
                    a=forward(a,t)
                    if inverse(a,t)!=chain[-1]:raise ValueError('inverse branch')
                    chain.append(a)
                if max(x.bit_length() for x in a)>4096 or a[:15] in seen:continue
                seen.add(a[:15]);out.append((lane,path,a,tuple(reversed(chain))));k+=1
            except (ValueError,ArithmeticError):continue
    return out

def features(a):
    a=tuple(a);n=len(a);d=[y-x for x,y in zip(a,a[1:])];dd=[y-x for x,y in zip(d,d[1:])];f=[n/25]
    for v in (a,d,dd):
        l=np.array([math.copysign(math.log2(abs(x)+1),1 if x>=0 else -1) for x in v]);ab=np.abs(l);scale=max(1.,float(ab.max()));f.extend([float(l.mean())/scale,float(l.std())/scale,float(ab.mean()),float(ab.max()),float(ab[-1]),sum(x==0 for x in v)/len(v),sum(x<0 for x in v)/len(v),len(set(v))/len(v),sum(y>=x for x,y in zip(v,v[1:]))/max(1,len(v)-1)])
        for j in (0,1,2,-3,-2,-1):f.append(float(l[j])/scale)
        for lag in range(1,6):f.append(sum(x==y for x,y in zip(v,v[lag:]))/max(1,len(v)-lag))
        for p in (2,3,5,7):f.extend([sum(x%p==0 for x in v)/len(v),len(set(x%p for x in v))/p])
    g=np.diff([math.log2(abs(x)+1) for x in a]);f.extend([float(g.mean()),float(g.std()),float(g[-1]),float(np.diff(g).mean()),float(np.diff(g).std())])
    for k in (2,3,4,5):
        p=1009;mat=[[a[i+j]%p for j in range(k)] for i in range(n-k+1)];rank=0
        for j in range(k):
            z=next((i for i in range(rank,len(mat)) if mat[i][j]),None)
            if z is None:continue
            mat[rank],mat[z]=mat[z],mat[rank];q=pow(mat[rank][j],-1,p)
            for i in range(rank+1,len(mat)):
                c=mat[i][j]*q%p
                if c:mat[i]=[(x-c*y)%p for x,y in zip(mat[i],mat[rank])]
            rank+=1
        f.append(rank/k)
    return np.array(f)

def rows(rs):
    X=[];y=[];T=[];t=[]
    for lane,path,a,chain in rs:
        for m in (15,25):
            X.append(features(chain[-1][:m]));y.append(lane)
            for i,b in enumerate(chain):T.append(features(b[:m]));t.append(path[i] if i<len(path) else 'stop')
    return np.array(X),np.array(y),np.array(T),np.array(t)

def export(model):
    sc,mlp=model.steps[0][1],model.steps[1][1]
    return dict(mean=sc.mean_.tolist(),scale=sc.scale_.tolist(),classes=mlp.classes_.tolist(),weights=[x.tolist() for x in mlp.coefs_],bias=[x.tolist() for x in mlp.intercepts_])
class Policy:
    def __init__(self,path):self.data=json.loads(Path(path).read_text());self.arr={k:([np.array(w) for w in d['weights']],[np.array(b) for b in d['bias']],np.array(d['mean']),np.array(d['scale'])) for k,d in self.data.items()}
    def prob(self,x,head):
        ws,bs,mean,scale=self.arr[head];v=(x-mean)/scale
        for i,(w,b) in enumerate(zip(ws,bs)):
            v=v@w+b
            if i+1<len(ws):v=np.maximum(0,v)
        v=np.exp(v-v.max(axis=-1,keepdims=True));return v/v.sum(axis=-1,keepdims=True)
    def scores(self,paths):
        lookup={p:b for p,b in paths}
        def get(p):
            if p not in lookup:lookup[p]=inverse(get(p[:-1]),p[-1])
            return lookup[p]
        for p,b in paths:
            for i in range(len(p)):get(p[:i])
        uniq=list(dict.fromkeys(lookup.values()));X=np.array([features(b) for b in uniq]);lp=self.prob(X,'lane');tp=self.prob(X,'transform');loc={b:i for i,b in enumerate(uniq)};lc=self.data['lane']['classes'];tc=self.data['transform']['classes'];scores={}
        for p,b in paths:
            i=loc[b];pr=tp[i,tc.index('stop')]
            for j,t in enumerate(p):pr*=tp[loc[lookup[p[:j]]],tc.index(t)]
            for lane in LANES[:3]:scores[p,lane]=float(pr*lp[i,lc.index(lane)])
        return scores

def train(out,count=240,test_count=70):
    from sklearn.neural_network import MLPClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    from sklearn.linear_model import LogisticRegression
    tr=generate(81801,count);te=generate(81802,test_count,exclude={a[:15] for _,_,a,_ in tr},exclude_base={ch[-1][:15] for _,_,_,ch in tr});X,y,T,t=rows(tr);Z,z,U,u=rows(te);report={};data={}
    for name,a,b,c,d in [('lane',X,y,Z,z),('transform',T,t,U,u)]:
        ml=make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(64,32),max_iter=85,random_state=818,batch_size=128));ml.fit(a,b)
        linear=make_pipeline(StandardScaler(),LogisticRegression(max_iter=400));linear.fit(a,b)
        probs=ml.predict_proba(c);classes=ml.classes_.tolist();top3=np.argsort(probs,axis=1)[:,-3:];report[name]=dict(train_examples=len(a),test_examples=len(c),accuracy=float(ml.score(c,d)),linear_accuracy=float(linear.score(c,d)),majority_accuracy=max(Counter(d).values())/len(d),top3=float(np.mean([classes.index(v) in ix for v,ix in zip(d,top3)])),classes=classes,parameters=sum(x.size for x in ml.steps[1][1].coefs_+ml.steps[1][1].intercepts_));data[name]=export(ml)
    Path(out).write_text(json.dumps(data,separators=(',',':')));report.update(train_sequences=len(tr),test_sequences=len(te),seed_train=81801,seed_test=81802,training_prefixes=[15,25],features=X.shape[1]);Path(out).with_suffix('.metrics.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
    with Path(out).with_suffix('.synthetic.jsonl').open('w') as f:
        for i,(lane,path,a,_) in enumerate(te):f.write(json.dumps(dict(id=f'syn{i}',lane=lane,path=path,terms=a))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='policy8.json');p.add_argument('--count',type=int,default=240);p.add_argument('--test-count',type=int,default=70);a=p.parse_args();train(a.out,a.count,a.test_count)
