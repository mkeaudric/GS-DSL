import os,time,json
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
from common import *
from specialist import inputs,feature_rows,score
from patterns import exact
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
def main():
    arg=args('Refit on 2720 development IDs only')
    # No evaluation predictions or labels enter training.
    rows,data,dev,_=load(arg.package,arg.run)
    batches=[];targets=[];t0=time.perf_counter();queries=0
    for i in sorted(dev):
        for n in (15,25):
            a=data[i][:n];row=rows[i,n]
            match=exact(a)
            if match and match[1][1][0]!='radix_digits':continue
            offsets=(0,2,4) if row['status']=='abstain' else (0,)
            for drop in offsets:
                m=n-drop
                info=inputs(row) if not drop else (None,(),'')
                opts,features=feature_rows(a[:m],info)
                batches.append(np.asarray(features,dtype=np.float32))
                targets.extend(int(v==data[i][m]) for v in opts)
                queries+=1
    X=np.vstack(batches);del batches
    print('Train',queries,X.shape,sum(targets),round(time.perf_counter()-t0,2),flush=True)
    clf=HistGradientBoostingClassifier(max_iter=130,learning_rate=.065,max_leaf_nodes=15,min_samples_leaf=35,
        l2_regularization=2,early_stopping=False,random_state=10103).fit(X,targets)
    trees=[]
    for stage in clf._predictors:
        trees.append([[int(v['feature_idx']),float(v['num_threshold']),int(v['left']),int(v['right']),float(v['value'])] for v in stage[0].nodes])
    model=dict(intercept=float(clf._baseline_prediction[0,0]),trees=trees,queries=queries,positives=sum(targets),shape=X.shape)
    for v,s in zip(X[::37],clf.decision_function(X[::37])):
        check(abs(score(model,v.tolist())-s)<1e-8,'export error')
    (arg.out/'specialist.json').write_text(json.dumps(model,separators=(',',':'))+'\n',encoding='utf8')
    print('Train done',time.perf_counter()-t0)
if __name__=='__main__':main()
