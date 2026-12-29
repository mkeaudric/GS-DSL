"""Stage 10A. Run from the folder containing rank.py. No engine search."""
import argparse, json, hashlib, os
from pathlib import Path
from collections import Counter
from itertools import product

from rank import features, select
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:
    os.environ[key]='1'
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf8'))
def save(path,data):path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def hits(pred,truth,k,relative=False):
    if pred is None:return False
    if relative:return all(abs(x-y)*10**10<=abs(y) for x,y in zip(pred[:k],truth[:k]))
    return pred[:k]==truth[:k]
def fit(rows):
    from sklearn.ensemble import GradientBoostingClassifier
    X=[];Y=[]
    for a,c,old,t in rows:
        if len(c)>1 and t in c:
            X.extend(features(a,c,old))
            Y.extend([int(p==t) for p in c])
    print('Training queries and candidates',sum(Y),len(Y),flush=True)
    clf=GradientBoostingClassifier(n_estimators=100,max_depth=3,min_samples_leaf=15,
          learning_rate=0.07,random_state=90419).fit(X,Y)
    trees=[]
    for stage in clf.estimators_:
        t=stage[0].tree_
        trees.append(list(zip(t.feature.tolist(),t.threshold.tolist(),t.children_left.tolist(),
                          t.children_right.tolist(),t.value[:,0,0].tolist())))
    return {'format':'rank-only-v1','n_features':len(X[0]),'queries':sum(Y),'examples':len(Y),'trees':trees},clf

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('package',type=Path,help='Unpacked Stage 9F directory')
    ap.add_argument('run',type=Path,help='Directory containing the three 9F outputs')
    ap.add_argument('--out',type=Path,default=Path('replay'))
    ap.add_argument('--refit',action='store_true',help='Refit using only known development IDs')
    args=ap.parse_args()
    d=args.package; r=args.run; out=args.out; out.mkdir(parents=True,exist_ok=True)
    m=load(r/'manifest.json'); s=load(r/'summary.json')
    eng=d/'experiments'/'engine'
    require(digest(d/'OEIS_easy.txt')==m['dataset_sha256']=='77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e','dataset')
    require(digest(d/'benchmark_full.py')==m['runner_sha256'],'runner')
    for f,h in m['engine_files'].items():
        require(Path(f).name==f and digest(eng/f)==h,'engine '+f)
    data={}
    for line in (d/'OEIS_easy.txt').read_text(encoding='utf-8-sig').splitlines():
        if line.strip():
            i,series=line.split(None,1)
            data[i]=tuple(map(int,series.strip(', ').split(',')))
    dev=set(load(eng/'exposure9f.json')['known_development_ids'])
    seen={data[i][:15] for i in dev}
    test={i for i,a in data.items() if a[:15] not in seen}
    require((len(dev),len(test))==(2720,7008) and not dev&test,'split')
    rows={}
    with (r/'results.jsonl').open(encoding='utf8') as stream:
        for line in stream:
            x=json.loads(line);i=x['id'];n=x['input'];t=x['truth'];old=x['prediction'];c=x.get('retrieved_forecasts',[])
            require((i,n) not in rows and list(data[i][n:n+10])==t,'key/target')
            require((old is None and not c) or old in c,'pool')
            for k in (1,10):
                for rel in (True,False):
                    require(hits(old,t,k,rel)==x[('relative_' if rel else '')+'next'+str(k)],'metric')
            require((t in c)==x['retrieved_oracle_next10'],'oracle')
            rows[i,n]=(data[i][:n],c,old,t)
    require(set(rows)==set(product(data,(15,25))) and set(m['ids'])==set(data) and s['complete'],'coverage')
    clf=None
    if args.refit:
        model,clf=fit([rows[i,n] for i in sorted(dev) for n in (15,25)])
        save(out/'model.json',model)
    else:model=load(Path(__file__).with_name('model.json'))
    report={'train_ids':len(dev),'eval_ids':len(test),'excluded_alias_ids':len(data)-len(dev)-len(test),
         'results_sha256':digest(r/'results.jsonl'),'all_9F':{},'held_out_from_ranker':{}}
    with (out/'switches.jsonl').open('w',encoding='utf8') as stream:
        for n in [15,25]:
            A=Counter(); B=Counter()
            for i in sorted(data):
                a,c,old,t=rows[i,n]
                for k in (1,10):
                    A['next'+str(k)]+=hits(old,t,k)
                    A['oracle'+str(k)]+=any(hits(p,t,k) for p in c)
                if i not in test:continue
                new=select(a,c,old,model)
                if clf is not None and len(c)>1:
                    scores=clf.decision_function(features(a,c,old))
                    require(max(scores)-scores[c.index(new)]<1.e-10,'model export')
                B['answered']+=old is not None
                B['changed']+=new!=old
                if new!=old:stream.write(json.dumps(dict(id=i,input=n,old=old,new=new,truth=t))+'\n')
                for k in (1,10):
                    key='next'+str(k)+'_'
                    h0=hits(old,t,k);h1=hits(new,t,k)
                    B[key+'9F']+=h0;B[key+'10A']+=h1
                    B[key+'oracle']+=any(hits(p,t,k) for p in c)
                    B[key+'gain']+=h1 and not h0;B[key+'loss']+=h0 and not h1
            for k in (1,10):
                key='next'+str(k)+'_'
                require(A['next'+str(k)]==s['groups']['all'][str(n)]['hits']['next'+str(k)],'summary')
                B[key+'delta_pp']=100*(B[key+'10A']-B[key+'9F'])/len(test)
            report['all_9F'][str(n)]=dict(A)
            report['held_out_from_ranker'][str(n)]=dict(B)
            print(n,A,B,flush=True)
    save(out/'metrics.json',report)
if __name__=='__main__':main()
