# GS-DSL Basic — Discovery case study 03
## Full-prime-support sublattices and transitive commuting permutations

**Target:** OEIS A049060, the multiplicative signed divisor sum.  
**Status:** exact identities proved; independently verified; candidate OEIS comments and a candidate new sequence. Global novelty is not established.

### 1. Actual automated experiment

The historical GS-DSL Stage 10D benchmark evidence was used to select A049060 (not as an independent holdout). The unmodified Basic engine was rerun with only the 25 initial terms, without the OEIS identifier, definition, or future terms. The engine returned

    ('mult', ('prime_power', 2, 1, 0, -2), 0, 'raw', ())

with one matching trace. The Stage 10E selector retained it. The ten forecasts were

    12,38,30,28,8,30,61,20,16,24.

All ten forecasts were exact. In the catalogue this rule means the multiplicative function

    a(1)=1,
    a(p^e)=1+p+...+p^e-2 = sigma(p^e)-2  (e>=1).

The formula is already listed in A049060, so rediscovering it does not constitute a new mathematical result. The original compiler lacks a prime_power emitter. A049060.gs is therefore an explicit manual translation of the inferred formula into the original timed GS-DSL interpreter. Its 100-tick stride is a bounded scheduler verified for n<=1000, not a claim that the same fixed stride works for all n. Similarly, Full_Support_3D.gs is a manually derived extension, not another automatic discovery.

### 2. From the local rule to sublattices

For a full-rank sublattice L <= Z^2 of finite index n, write o_i(L) for the additive order of the image of the i-th standard basis vector e_i in Z^2/L. Write rad(n) for the product of the distinct prime divisors of n, with rad(1)=1.

**Theorem 1.** A049060(n) counts index-n sublattices L of Z^2 such that

    rad(o_1(L))=rad(o_2(L))=rad(n).

Equivalently, each standard generator has nonzero image in every primary component of the quotient. The requirement concerns prime support, NOT necessarily order n.

Proof. Via the primary decomposition of Z^2/L, specifying L of index n is equivalent to specifying independent sublattices L_p of index p^e in Z^2 for each p^e || n. In the opposite direction intersect the L_p; the quotient is the direct product (the associated finite quotients have coprime orders). The full-prime-support requirement means e_1,e_2 are nonzero in each quotient Z^2/L_p.

The total number of index-p^e sublattices is 1+p+...+p^e, by Hermite normal form (HNF). Precisely one of these contains e_1 (Z x p^e Z), and precisely one contains e_2 (p^e Z x Z). For e>=1 they are distinct. Thus omitting them leaves sigma(p^e)-2, the inferred factor, and multiplying over p gives A049060.

### 3. Exact two-axis order refinement

**Theorem 2.** Let N_n(u,v) count all index-n sublattices of Z^2 (without the full-prime-support restriction) such that o_1=u and o_2=v. Then

    N_n(u,v) = phi(uv/n)  if u|n, v|n and n|uv;
               0          otherwise.

Proof. There is a unique column HNF

    [[d,b],
     [0,c]]  with dc=n and 0<=b<d.

The first axis order is d. For the second axis, t e_2 lies in L precisely when c divides t and d divides b(t/c). Hence

    o_1=d, o_2=cd/gcd(d,b)=n/gcd(d,b).

Fixing d=u and v prescribes gcd(u,b)=n/v. There are phi(uv/n) such residues b mod u if n/v divides u, including the phi(1)=1 case b=0. This proves the refinement.

In particular,

    A049060(n) =
       sum_{u,v|n; n|uv; rad(u)=rad(v)=rad(n)} phi(uv/n).

For n=4, the qualifying orders are u,v in {2,4}. The exact histogram is [[1,1],[1,2]], of total 5. For squarefree n only u=v=n can qualify: a(n)=phi(n), a known local consequence, now with a counting interpretation.

A weighted refinement by exact prime-power orders also follows:

    Q_{p,e}(x,y) =
        sum_{1<=h,j<=e; h+j>=e} phi(p^(h+j-e)) x^h y^j.

Its evaluation at x=y=1 recovers a(p^e).

### 4. Commuting permutations and colored directed graphs

**Theorem 3.** The number of ordered pairs (s,t) of permutations in S_n that commute, generate a transitive action, and satisfy

    rad(ord(s))=rad(ord(t))=rad(n)

is (n-1)! A049060(n).

More generally, the number of commuting transitive ordered pairs with exact orders (u,v) is (n-1)! N_n(u,v).

Proof. Commuting permutations define a Z^2-action. In a transitive action of an abelian group, the stabilizer of every point is the same and equals the kernel L. The quotient Z^2/L acts regularly. Up to simultaneous conjugacy, its two marked generators determine a unique pair of permutations; the corresponding L is unique. There are n! labelings of its n-point set, and the centralizer has order n: a permutation commuting with both generators is determined by the image of one point, and every translation is such a permutation. Thus each conjugacy class has size n!/n=(n-1)!. The orders of the two permutations agree with the two axis orders of the quotient, proving both statements.

Equivalently, A049060 counts isomorphism classes of connected two-colored directed Cayley graphs of finite quotients of Z^2 with nonzero generator image in every primary component. Edges of each color form disjoint cycles of the corresponding generator order. The colors are distinguished and automorphisms preserve colors and directions.

The general correspondence between transitive abelian actions and finite-index subgroups is classical (see related OEIS A399972/A400379). The specific restriction and the exact connection to A049060 were not found in the inspected entry or targeted searches.

### 5. General dimension and a candidate new sequence

For dimension d>=1 define A_d(n) to count sublattices L<=Z^d of index n such that every axis generator has order with radical rad(n). Then A_d is multiplicative, A_d(1)=1, A_2(n)=A049060(n). It also counts isomorphism classes of transitive ordered commuting d-tuples satisfying the same order restriction, with (n-1)! labelings per class.

Let h_k(p^e) count index-p^e sublattices of Z^k. Counting HNFs gives the local ordinary generating function

    sum_{e>=0} h_k(p^e)t^e = product_{i=0}^{k-1}(1-p^i t)^(-1),

including h_0(1)=1 and h_0(p^e)=0 for e>0. If a given set of j axis vectors belongs to a local sublattice L_p, then projecting away those axes gives a unique index-p^e sublattice of Z^(d-j), and conversely. Hence by inclusion-exclusion, for e>=1,

    A_d(p^e) = sum_{j=0}^d (-1)^j binom(d,j) h_{d-j}(p^e).

In particular,

    A_3(p^e) = h_3(p^e)-3 h_2(p^e)+3,
    h_3(p^e) = sum_{j,k>=0; j+k<=e} p^(j+2k),
    h_2(p^e) = 1+p+...+p^e.

This connects the original sequence to A000203 (unrestricted 2D lattice count, sigma) and A001001 (unrestricted 3D lattice count).

The derived local OGF simplifies to

    sum_{e>=0} A_3(p^e)t^e =
        (1-3p t+3p^3 t^2)/((1-t)(1-pt)(1-p^2 t)).

For prime p, the value is (p-1)^2. The first terms, starting at n=1, are

    1,1,4,17,16,4,36,113,94,16,100,68,144,36,64,561,256,94,324,272,...

An exact OEIS search using the first 12 terms returned null on 2026-12-27 (client date). See a3_search.json. This is a candidate for a new OEIS submission, not assurance of global novelty or acceptance.

**Asymptotic consequence.** The Dirichlet series of A_3 is, for Re(s)>3,

    sum A_3(n)/n^s =
       zeta(s) zeta(s-1) zeta(s-2)
       product_p (1-3p^(1-s)+3p^(3-2s)).

Consequently,

    sum_{n<=x} A_3(n) ~ C_3 x^3,

    C_3 = (zeta(3) zeta(2)/3) product_p (1-3/p^2+3/p^3).

Proof. The product after removing zeta(s-2) defines a Dirichlet series G(s)=sum g(n)n^(-s) absolutely convergent for Re(s)>2 (the Euler product is absolutely convergent there and both remaining zeta factors converge absolutely). Hence A_3=id^2 * g by Euler factors. The summatory identity is sum_{d<=x}g(d) sum_{k<=x/d} k^2. After dividing by x^3, dominated convergence using sum |g(d)|/d^3<infinity yields G(3)/3. Every Euler factor of G(3) is positive and the product converges to a positive limit.

### 6. Verification

- 10/10 withheld terms predicted correctly, and DSL replay matched all 71 historical snapshot terms.
- All 100,000 terms of the OEIS b-file agree with the inferred multiplicative rule and independently calculated signed divisor sum.
- The original interpreter reproduced the first 1,000 values of the manually compiled 2D program and the first 1,000 values of the new 3D program.
- Enumerated all 823,081 index-n HNFs of Z^2 for n=1..1000: the full set of 29,425 possible nonzero exact-order histogram cells and full-support totals match the theorems.
- Enumerated 147,935 index-n HNFs of Z^3 for n=1..60, independently determining all three actual axis orders; every total matched the formula.
- Brute-force commuting-permutation checks for n=1..6 (pairs) and n=1..5 (triples), using reachability for transitivity. All counts and pair order histograms agree.
- Verified 128 coefficients of the local rational 3D generating function for eight primes.

Every comparison uses exact integers.

### 7. Provenance and literature

The official internal A049060 entry (revision #49, October 20 2026) gives the signed sum, prime-power factors, and known summatory asymptotic, but does not list the sublattice/commuting permutation interpretation or exact-axis-order refinement. The unrestricted sublattice counting function, HNF, prime decompositions and regular abelian actions are standard results: the interpretation and formulas here are consequences of standard mathematics. Targeted searches for the sequence ID with lattice/Hermite/commuting permutations did not locate these connections. Global mathematical priority is unestablished.

- https://oeis.org/A049060 (original sequence)
- https://oeis.org/A000203 (sigma, index-n sublattices of Z^2)
- https://oeis.org/A001001 (index-n sublattices of Z^3)
- https://oeis.org/A160870 (generic finite-index subgroups of Z^d)
- https://oeis.org/A400379 (related transitive abelian permutation actions)
- https://oeis.org/A399972 (related commuting permutation enumeration)

The automated engine supplied the multiplicative prime-power structure. All new interpretations, exact-order refinement, proofs, generalized candidate, and native DSL translations were mathematical post-processing. This case was selected from previously observed benchmark results and does not test independent generalization. This investigation was originally released as a standalone supplement and is now incorporated in Appendix D.

### 8. Reproduction

Run from the extracted supplement. Existing source archive GSDSL_Basic and historical OEIS_easy.txt are required. The 100,000-term OEIS b-file is not redistributed.

```sh
python run.py --basic /path/to/GSDSL_Basic --data /path/to/OEIS_easy.txt --out .
curl -fL https://oeis.org/A049060/b049060.txt -o b049060.txt
python verify.py --basic /path/to/GSDSL_Basic --bfile b049060.txt --out .
```
