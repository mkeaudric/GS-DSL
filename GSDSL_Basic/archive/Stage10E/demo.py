"""Standalone 10E-only synthesis and archived prefix collision demo."""
from common import *
from select10e import select
import argparse
sys.path.insert(0,str(HERE/'runtime'))
from gsdsl_stage7c2 import parse

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--prefix',nargs='+',type=int,help='15 or 25 integers separated by spaces')
    cli.add_argument('--steps',type=int,choices=range(1,31),default=30,metavar='1..30')
    a=cli.parse_args()
    x=tuple(a.prefix or [1, 1, 2, 2, 3, 4, 5, 6, 7, 8, 11, 12, 15, 16, 19, 22, 25, 28, 31, 34, 40, 43, 49, 52, 58])
    if len(x) not in (15,25):cli.error('Gunakan 15 atau 25 suku.')
    y=select(parse,x,None,None)
    if y['action']!='synthesis':
        print('Modul 10E tidak memilih program untuk prefiks ini.');return
    print(y['family'],y['parameters'])
    print(y['source'])
    trace=parse(y['source']).terms(len(x)+a.steps)
    print('Prediksi',trace[len(x):])
    if not a.prefix:
        print('Suku ke-51 pada data asli adalah 341 untuk A000008 dan 342 untuk A001312.')
if __name__=='__main__':main()
