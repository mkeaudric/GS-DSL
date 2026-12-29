"""Inspect a forecast and its source when available."""
from common import *
import argparse
def find(path,k):
    with path.open(encoding='utf8') as fp:
        for x in map(json.loads,fp):
            if (x['id'],x['input'])==k:return x
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('id')
    ap.add_argument('length',choices=(15,25),type=int)
    ap.add_argument('--run',type=Path,help='Optional 9F run directory to print legacy source')
    a=ap.parse_args();k=a.id.upper(),a.length
    folder=HERE/'evidence'
    x=find(folder/'predictions.jsonl',k)
    if x is None:ap.error('ID di luar 7.008 barisan evaluasi.')
    src=x.pop('source',None)
    print(json.dumps(x,indent=2))
    z=find(folder/'extended.jsonl',k) or find(folder/'recovered.jsonl',k) or find(folder/'legacy.jsonl',k)
    if z:
        route=z['origin']
        if route=='9F' and a.run:src=find(a.run/'results.jsonl',k)['program']
        if route=='10B':src=find(HERE/'programs10b.jsonl',k)['source']
        if route=='10D':src=find(HERE/'Stage10D/evidence/programs.jsonl',k)['source']
        if route=='10E-replay':src=z.get('source')
        print('Asal program',route)
        print('Hasil eksekusi',z.get('future',z.get('error')))
        if z.get('limits'):print('Batas eksekusi',z['limits'])
    if src:print(src)
    elif z and z['origin']=='9F':print('Tambahkan --run untuk melihat program dari log 9F.')
    else:print('Tidak ada sumber terverifikasi untuk blok ini.')
if __name__=='__main__':main()
