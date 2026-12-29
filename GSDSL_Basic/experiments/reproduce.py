"""Replay graph search from raw prefixes. No old output is an input to discovery."""
from pathlib import Path
import hashlib,json,sys,os,subprocess,tempfile,multiprocessing as mp
if not __debug__: raise RuntimeError("Run without -O")
base = Path(__file__).resolve().parent
engine = base/'engine'
sys.path.insert(0,str(engine))
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
import stage89,stage89x,stage89g
from benchmark_tm import read_data

def run(a):
    old = stage89.discover(a)[0] or stage89x.discover(a)
    inc = old[0]['prediction'] if old else None
    cs,stats = stage89g.discover(a)
    pred = inc if inc is not None else (cs[0]['prediction'] if cs else None)
    return dict(old=inc,new=pred,candidates=cs,stats=stats)

def call(name,*args):
    subprocess.run([sys.executable,base/name,engine,*args],check=True)

if __name__=='__main__':
    path=Path(sys.argv[1]).resolve()
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e'
    cases=[(i,m,a) for i,a in read_data(path) for m in (15,25)]
    assert len(cases)==20000
    stage89g.tree_index()
    digest=hashlib.sha256()
    with tempfile.TemporaryDirectory() as folder:
        data=Path(folder)/'replay.jsonl'
        with data.open('w') as f,mp.Pool(int(os.environ.get('GS_JOBS','6'))) as pool:
            forecasts=pool.imap(run,(a[:m] for i,m,a in cases),16)
            for (i,m,a),r in zip(cases,forecasts,strict=True):
                r.update(id=i,input=m,truth=a[m:m+10])
                line=json.dumps(r,sort_keys=True)+'\n'
                digest.update(line.encode())
                f.write(line)
        print('Canonical record digest',digest.hexdigest(),flush=True)
        assert digest.hexdigest()==(base/'expected.sha256').read_text().strip()
        call('audit.py',path,data)
    call('trees.py')
    call('five.py')
