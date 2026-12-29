import argparse,os,json
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from pathlib import Path
from corpus import load
from numeric import train
from structure import structural
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('pkg',type=Path);ap.add_argument('run',type=Path)
    ap.add_argument('--out',type=Path,default=Path('refit.json'))
    args=ap.parse_args()
    rows,data,dev,test=load(args.pkg,args.run)
    examples=[]
    for i in sorted(dev):
        for n in (15,25):
            if rows[i,n]['status']!='abstain':continue
            a=data[i][:n]
            if structural(a):continue
            # One real cutoff and two internal one-step backtests, only on dev IDs.
            for j in (n-4,n-2,n):examples.append((a[:j],data[i][j]))
    m=train(examples);print({k:v for k,v in m.items() if k!='trees'})
    args.out.write_text(json.dumps(m,separators=(',',':'))+'\n')
if __name__=='__main__':main()
