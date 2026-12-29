"""Independent checks for the Hankel pencil / rectangular grid tree identity."""
import argparse,json,sys
from pathlib import Path
from itertools import combinations
p=argparse.ArgumentParser()
p.add_argument('--basic',type=Path,required=True)
p.add_argument('--out',type=Path,default=Path('.'))
p.add_argument('--bfiles',type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(a.basic.resolve()/'archive'/'Stage10E'/'runtime'))
from gsdsl_stage7c2 import parse

def bfile(name):
    out=[]
    for l in (a.bfiles/name).read_text().splitlines():
        l=l.strip()
        if l and not l.startswith('#'):out.append(tuple(map(int,l.split())))
    return out

def det(M):
    """Fraction-free Bareiss determinant, with exact division and row swaps."""
    M=[list(r) for r in M];n=len(M)
    if n==0:return 1
    prev=1;sgn=1
    for k in range(n-1):
        if M[k][k]==0:
            pivot=next((i for i in range(k+1,n) if M[i][k]),None)
            if pivot is None:return 0
            M[k],M[pivot]=M[pivot],M[k];sgn=-sgn
        d=M[k][k]
        for i in range(k+1,n):
            for j in range(k+1,n):
                q,r=divmod(d*M[i][j]-M[i][k]*M[k][j],prev)
                assert r==0
                M[i][j]=q
            M[i][k]=0
        prev=d
    return sgn*M[-1][-1]

def triangle(nmax):
    rows=[[1]]
    for n in range(1,nmax+1):
        old=rows[-1]
        def v(k):return old[k] if 0<=k<len(old) else 0
        rows.append([v(k-1)+4*v(k)+v(k+1) for k in range(n+1)])
    return rows

def grid_edges(u,v):
    return [(i*v+j,(i+1)*v+j) for i in range(u-1) for j in range(v)] + [(i*v+j,i*v+j+1) for i in range(u) for j in range(v-1)]

def grid_trees(u,v):
    N=u*v;L=[[0]*N for _ in range(N)]
    for i,j in grid_edges(u,v):
        L[i][j]-=1;L[j][i]-=1;L[i][i]+=1;L[j][j]+=1
    return det([r[:-1] for r in L[:-1]])

def brute_trees(u,v):
    N=u*v;total=0
    for E in combinations(grid_edges(u,v),N-1):
        parent=list(range(N))
        def root(x):
            while parent[x]!=x:x=parent[x]
            return x
        for x,y in E:
            rx,ry=root(x),root(y)
            if rx==ry:break
            parent[rx]=ry
        else:total+=1
    return total

def hankel_block(m,r,mom,z=0):
    if not m or not r:return 1
    return det([[(mom[i+j+1]+z*mom[i+j]) if c==d else (-mom[i+j] if abs(c-d)==1 else 0)
          for d in range(r) for j in range(m)] for c in range(r) for i in range(m)])

def dual_det(m,r,z=0):
    """Direct grounded Laplacian of the inner m*r faces, not moment counts."""
    if not m or not r:return 1
    N=m*r;L=[[int(i==j)*(4+z) for j in range(N)] for i in range(N)]
    for i,j in grid_edges(m,r):L[i][j]=L[j][i]=-1
    return det(L)

def grid_chebyshev(m,r,z=0):
    """Fast evaluation of det U_r(J_m/2), using the three-term polynomial recurrence."""
    if not m or not r:return 1
    if m>r:m,r=r,m
    I=[[int(i==j) for j in range(m)] for i in range(m)]
    prev=[[0]*m for _ in range(m)];cur=I
    for _ in range(r):
        nxt=[[(4+z)*cur[i][j]+(cur[i-1][j] if i else 0)+(cur[i+1][j] if i+1<m else 0)-prev[i][j] for j in range(m)] for i in range(m)]
        prev,cur=cur,nxt
    return det(cur)

tri=bfile('b052179.txt');moment=bfile('b005572.txt');tree=bfile('b116469.txt')
max_row=max(i for i,v in moment)
rows=triangle(max(max_row,100))
flat=[v for row in rows for v in row]
assert all(flat[i]==v for i,v in tri)
mom=[row[0] for row in rows]
assert all(mom[i]==v for i,v in moment)
trace=list(parse((a.out/'A052179.gs').read_text()).terms(120))
assert trace==flat[:120]

# Each grid identity is evaluated both from a moment block and from its
# ordinary vertex Laplacian cofactor on (m+1)*(r+1) vertices.
grid_checks=[];weighted_checks=0
for m in range(1,7):
    for r in range(1,7):
        d=hankel_block(m,r,mom)
        assert d==grid_trees(m+1,r+1)==dual_det(m,r)==grid_chebyshev(m,r)
        grid_checks.append(dict(m=m,r=r,trees=d))
        for z in (1,2,5):
            assert hankel_block(m,r,mom,z)==dual_det(m,r,z)==grid_chebyshev(m,r,z)
            weighted_checks+=1
for u,v in ((2,2),(2,3),(2,4),(3,3),(3,4)):
    assert brute_trees(u,v)==grid_trees(u,v)

# OEIS array is read by antidiagonals, row index 1 has dimensions (1,1).
coords=[(m,s-m) for s in range(2,53) for m in range(1,s)]
for i,v in tree:
    m,r=coords[i-1]
    assert grid_chebyshev(m-1,r-1)==v,(i,m,r)
# Additional two-shift identity, using independent Hankel determinant.
lad=[1,4]
for k in range(2,16):lad.append(4*lad[-1]-lad[-2])
shift=[]
for m in range(0,15):
    direct=det([[mom[i+j+2] for j in range(m)] for i in range(m)])
    assert direct==sum(x*x for x in lad[:m+1])
    shift.append(direct)
out=dict(oeis_triangle_terms=len(tri),oeis_return_terms=len(moment),
         native_runtime_terms=120,independent_rectangular_grids=len(grid_checks),
         grid_results=grid_checks,weighted_dual_grid_checks=weighted_checks,
         brute_grids=5,oeis_spanning_tree_array_terms=len(tree),
         two_shift_identity_checks=len(shift),two_shift_first_terms=shift)
(a.out/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='grid_results'},indent=2))
