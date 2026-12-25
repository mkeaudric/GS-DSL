"""Look up an archived forecast without the original data or any dependencies."""
import argparse
import json
from pathlib import Path

def read(root, name, key):
    with (root/name).open(encoding='utf8') as rows:
        for row in map(json.loads, rows):
            if (row['id'], row['input']) == key:
                return row

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('id')
    parser.add_argument('length', type=int, choices=(15,25))
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent/'evidence')
    args=parser.parse_args()
    key = args.id.upper(),args.length
    x = read(args.out, 'predictions.jsonl', key)
    if x is None:
        parser.error('ID di luar 7.008 barisan evaluasi.')
    print(json.dumps(x,indent=2))
    program = read(args.out, 'programs.jsonl', key)
    print(program['source'] if program else 'Tidak ada ekspor GS-DSL baru yang lolos pemeriksaan untuk kasus ini.')
    v=read(args.out,'diagnostic_vectors.jsonl',key)
    print('Vektor diagnostik pascaevaluasi',v['vector'])
if __name__=='__main__':
    main()
