"""Exact finite-state GS-DSL equivalence and reduction (requires sympy).
Rows represent populations. Natural-number matrices represent actual trees;
linear_minimize may return signed/rational coefficients, not a tree DSL.
"""
from dataclasses import dataclass
from itertools import product
import sympy as sp

@dataclass
class Model:
    mu: sp.Matrix
    P: sp.Matrix
    w: sp.Matrix

    @classmethod
    def make(cls, mu, P, w):
        return cls(sp.Matrix([mu]), sp.Matrix(P), sp.Matrix(w))

    @property
    def d(self):
        return self.P.rows

    def terms(self, n):
        v = self.mu
        out = []
        for _ in range(n):
            out.append((v*self.w)[0])
            v = v*self.P
        return out

    def gf(self):
        x = sp.Symbol('x')
        return sp.cancel((self.mu*(sp.eye(self.d)-x*self.P).inv()*self.w)[0])

    def add_edge(self, i, j, c=1):
        q = self.P.copy(); q[i,j] += c
        return Model(self.mu.copy(), q, self.w.copy())


def equivalent(a, b):
    """Returns (equivalent, first differing index or None)."""
    for i, (u, v) in enumerate(zip(a.terms(a.d+b.d), b.terms(a.d+b.d))):
        if u != v:
            return False, i
    return True, None


def linear_minimize(a):
    """Canonical recurrence realization over Q, None for the zero series."""
    d = a.d
    s = a.terms(2*d)
    H = sp.Matrix(d,d,lambda i,j:s[i+j])
    r = H.rank()
    if r == 0:
        return None, 0
    K = H[:r,:r]
    # Leading r x r Hankel is invertible for a minimal unary realization.
    assert K.det() != 0
    c = K.inv()*sp.Matrix(s[r:2*r])
    P = sp.zeros(r)
    for j in range(r-1):
        P[j+1,j]=1
    P[:,r-1]=c
    return Model(sp.Matrix([s[:r]]),P,sp.eye(r)[:,0]), r


def lump(a):
    """Coarsest output-preserving equitable partition; exact on N."""
    blocks = {}
    for i in range(a.d):
        blocks.setdefault(a.w[i], []).append(i)
    blocks = list(blocks.values())
    while True:
        refined = []
        for block in blocks:
            groups = {}
            for i in block:
                sig = tuple(sum(a.P[i,j] for j in B) for B in blocks)
                groups.setdefault(sig, []).append(i)
            refined.extend(groups.values())
        if refined == blocks:
            break
        blocks = refined
    q = sp.Matrix(len(blocks),len(blocks),lambda i,j:sum(a.P[blocks[i][0],k] for k in blocks[j]))
    mu = sp.Matrix([[sum(a.mu[k] for k in B) for B in blocks]])
    w = sp.Matrix([a.w[B[0]] for B in blocks])
    return Model(mu,q,w), blocks


def local_signature(a, i, j):
    """Return A, U, H in B_c=A+cxU/(1-cxH)."""
    x = sp.Symbol('x')
    R = (sp.eye(a.d)-x*a.P).inv()
    A = sp.cancel((a.mu*R*a.w)[0])
    U = sp.cancel((a.mu*R)[i]*(R*a.w)[j])
    H = sp.cancel(R[j,i])
    return A,U,H


def edit_equivalent(a, i, j, b, k, l):
    A,U,H = local_signature(a,i,j)
    B,V,J = local_signature(b,k,l)
    return A==B and U==V and (U==0 or H==J)


def bounded_natural_search(target, d):
    """Exact exhaustive decision for at most d states over N.
    Illustrative only: exponential in d*d and coefficient bound.
    Zero series represented by one state with zero observation.
    """
    if all(t==0 for t in target.terms(target.d)):
        return Model.make([0],[[0]],[0]) if d >= 1 else None
    for k in range(1,d+1):
        s=target.terms(2*k)
        M=int(max(s))
        if M < 1:
            continue
        for entries in product(range(M+1),repeat=k*k+2*k):
            mu=entries[:k]; flat=entries[k:k+k*k]; w=entries[-k:]
            if not any(mu) or not any(w):
                continue
            # Cheap integer simulation before constructing SymPy matrices.
            v=list(mu); match=True
            for want in target.terms(target.d+k):
                if sum(v[i]*w[i] for i in range(k))!=want:
                    match=False; break
                v=[sum(v[i]*flat[i*k+j] for i in range(k)) for j in range(k)]
            if match:
                return Model.make(mu,[flat[i*k:(i+1)*k] for i in range(k)],w)
    return None


def demo():
    import random
    rng=random.Random(2026)
    a=Model.make([1],[[2]],[1])
    b=Model.make([1,0],[[0,2],[2,0]],[1,1])
    assert equivalent(a,b)==(True,None)
    q,blocks=lump(b)
    assert q.d==1 and equivalent(a,q)[0]
    print('2^n:',b.d,'->',q.d,'states; blocks:',blocks)
    cyc=Model.make([1,1,0,0],[[0,1,0,0],[0,0,1,0],[0,0,0,1],[1,0,0,0]],[1,1,0,0])
    lin,r=linear_minimize(cyc)
    assert r==3 and equivalent(cyc,lin)[0]
    print('period-4:',cyc.terms(8),'rank:',r,'linear P:',lin.P.tolist())
    print('period-4 GF:',cyc.gf())
    assert not edit_equivalent(a,0,0,b,0,0)
    print('local edit:',a.add_edge(0,0).terms(6),b.add_edge(0,0).terms(6))
    e=bounded_natural_search(b,1)
    assert e is not None and equivalent(b,e)[0]
    for _ in range(100):
        d=rng.randint(1,6)
        t=Model.make([rng.randrange(3) for i in range(d)],[[rng.randrange(3) for j in range(d)] for i in range(d)],[rng.randrange(3) for i in range(d)])
        m,r=linear_minimize(t)
        if m is None:
            assert not any(t.terms(2*d))
        else:
            assert equivalent(t,m)[0]
        l,_=lump(t)
        assert equivalent(t,l)[0]
    x=sp.Symbol('x')
    for _ in range(15):
        d=rng.randint(1,3)
        t=Model.make([rng.randrange(2) for i in range(d)],[[rng.randrange(2) for j in range(d)] for i in range(d)],[rng.randrange(2) for i in range(d)])
        i,j=rng.randrange(d),rng.randrange(d)
        A,U,H=local_signature(t,i,j)
        for c in (0,1,2):
            assert sp.cancel(t.add_edge(i,j,c).gf()-A-c*x*U/(1-c*x*H))==0
    print('PASS: 100 randomized linear/lump reductions; 45 local-edit GF identities; bounded search example.')

if __name__=='__main__':
    demo()
