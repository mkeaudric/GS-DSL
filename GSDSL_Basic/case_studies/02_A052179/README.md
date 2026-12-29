# GS-DSL Basic — Discovery case study 02
## From cubic-lattice walk counts to rectangular-grid spanning trees through a block Hankel determinant

**Status:** proved identity, exact computational checks, candidate OEIS cross-reference. Global priority is not established. This is a case study, not an independent accuracy benchmark.

### 1. Automated result

The target is [OEIS A052179](https://oeis.org/A052179), a triangle arising in cubic-lattice walk enumeration. The historical Stage 10D archive was used to choose the case. The unmodified archived Basic engine was run again with only the first 25 terms of the sequence, not its identifier, description, or suffix. The catalogue search returned

    ('columns', ('row_convolution', 1, 4, 1, 2), 0, 'raw', ())

with one matching trace. The Stage 10E selector retained the result. The next ten terms were

    245, 24, 1, 42508, 48286, 28476, 10318, 2380, 342, 28

and all matched exactly. The original native compiler lacks a row_convolution emitter. The discovered rule was therefore explicitly translated into the timed weighted graph A052179.gs and executed with the unmodified original DSL interpreter; this translation is manual, not claimed as an automatic compiler feature. The interpreter reproduced all 47 terms of the historical dataset and the first 120 terms from the independent recurrence. The recurrence matched all 5,050 entries (100 complete triangular rows) in the current OEIS b-file.

Write T(n,k) for the resulting triangle with T(0,0)=1, T(n,k)=0 outside 0<=k<=n. Its transitions are

    (n,k) -> (n+1,k-1) with weight 1 if k>=1
    (n,k) -> (n+1,k)   with weight 4
    (n,k) -> (n+1,k+1) with weight 1.

Thus T(n+1,k)=T(n,k-1)+4T(n,k)+T(n,k+1). This recurrence and the one-dimensional weighted path interpretation are already known and are not the contribution.

### 2. The block Hankel identity

Let a(n)=T(n,0), the sequence [A005572](https://oeis.org/A005572). Define the size-m Hankel matrices

    H_0(m) = (a(i+j))_{0<=i,j<m}
    H_1(m) = (a(i+j+1))_{0<=i,j<m}.

Let P_l denote the path graph on l vertices, A(G) its adjacency matrix, and tau(G) the number of spanning trees of G. Then, for every m,r >= 1,

    tau(P_(m+1) square P_(r+1)) =
        det(I_r tensor H_1(m) - A(P_r) tensor H_0(m)).

In block form, the determinant has H_1 on the diagonal, -H_0 on the two adjacent block diagonals, and zero blocks elsewhere.

This connects the walk sequence A005572 and triangular growth A052179 to the two-dimensional spanning-tree array [A116469](https://oeis.org/A116469).

**Proof.** Let J be the infinite symmetric tridiagonal operator on nonnegative heights, with diagonal 4 and both adjacent diagonals 1. The inferred transitions give T(n,k)=(J^n)_(0,k), in particular a(n)=(J^n)_(0,0).

Let T_m be the first m rows and columns of T. It is unit lower triangular: reaching height n in n steps requires all n steps to be upward, with weight one. Hence det(T_m)=1. Let J_m be the leading m-by-m submatrix of J. Symmetry and support of the rows imply

    H_0 = T_m T_m^T,
    H_1 = T_m J_m T_m^T.

Indeed, the (i,j) entries are e_0^T J^(i+j) e_0 and e_0^T J^(i+j+1) e_0. The second identity uses a single intervening J edge and i,j<m. The block Hankel matrix is congruent by I_r tensor T_m to B = I_r tensor J_m - A(P_r) tensor I_m. The congruence does not change its determinant.

Conjugating B by I_r tensor diag(1,-1,1,-1,...) turns the positive off-diagonals inside J_m into negative ones. Consequently its determinant is

    det(4 I_(mr) - A(P_r square P_m)).

Consider the planar dual of the (m+1)-by-(r+1) rectangular grid. Its mr bounded square faces have degree four (including parallel edges from boundary squares to the exterior face). The adjacency among bounded faces is precisely P_r square P_m. Removing the row and column of the exterior face from the dual Laplacian gives exactly 4I - A(P_r square P_m). The matrix-tree theorem yields the number of dual spanning trees, which equals the number of primal spanning trees by the complementary-edge bijection for planar duals. This proves the identity.

Example: m=r=2. (Corrected a transcription error in the standalone note: a(3)=76, not 78; the original verification used 76.) The 3-by-3 grid has

    H_0 = [[1,4],[4,17]], H_1 = [[4,17],[17,76]]
    det([[ 4,17,-1, -4],
         [17,76,-4,-17],
         [-1,-4, 4, 17],
         [-4,-17,17,76]]) = 192.

### 3. Spectral and weighted generalizations

For all m,r >= 1 and indeterminate z,

    det(I_r tensor (H_1+z H_0) - A(P_r) tensor H_0)
       = det((4+z) I_(mr) - A(P_r square P_m)).

For nonnegative integer z this counts spanning trees of the dual graph after adding z parallel edges from each bounded face to the exterior vertex, by the same proof. The expression is a polynomial and its z=0 value is the usual grid spanning-tree count.

Let U_j be the Chebyshev polynomial of the second kind. Diagonalizing A(P_r) (whose eigenvalues are 2 cos(h pi/(r+1))) yields the alternative form

    tau(P_(m+1) square P_(r+1)) =
        product_{h=1..r} det(H_1 - 2 cos(h pi/(r+1)) H_0).

Each factor equals U_m(2-cos(h pi/(r+1))). The spectral product is equivalent to the known resultant expression under A116469, so it is not presented as a novel enumeration formula by itself. One can also compute the block determinant using an m-by-m determinant det U_r(J_m/2); this is used for the larger b-file validation.

A special case r=1 is the ladder graph:

    det H_1(m) = U_m(2) = A001353(m+1).

The sequence is 1,4,15,56,209,... with m=0 included by the empty determinant convention.

### 4. A further consequence: a candidate new sequence

Define H_2(m)=(a(i+j+2))_{0<=i,j<m} and d_m=U_m(2). Then

    det H_2(m) = sum_{j=0..m} d_j^2.

Proof: the same moment factorization gives H_2=T_m (J^2)_[m] T_m^T, where (J^2)_[m] is the leading principal submatrix of the infinite square, not the square of the leading submatrix. For m>=1 exactly one boundary edge leaves and returns, so (J^2)_[m]=J_m^2+ee^T for the final unit vector e. By the matrix determinant lemma and the tridiagonal cofactor identity (adj J_m e)_j=(-1)^(m-1-j)d_j for j=0,...,m-1, the determinant equals d_m^2+sum_{j<m}d_j^2. For m=0 both sides equal 1.

Since d_0=1, d_1=4 and d_m=4d_(m-1)-d_(m-2), the generating function for their squared partial sums is

    (1+x)/((1-x)^2*(1-14x+x^2)).

The first terms are 1, 17, 242, 3378, 47059, 655459, 9129380, 127155876, 1771052901, ...

An exact OEIS search for the first six terms returned null on the date of the experiment. This is a candidate sequence for further review, not proof that no equivalent occurrence exists or that OEIS will accept it. General Hankel evaluations for Motzkin moments are known; this explicit specialization follows from existing general theory.

### 5. Computational checks

- 5,050/5,050 flattened A052179 b-file terms matched the inferred recurrence.
- 201/201 A005572 b-file terms matched the return counts.
- 1,275/1,275 flattened A116469 terms matched the Chebyshev evaluation of the block identity.
- 36 rectangular grids (m,r in 1..6, grid sizes 2..7 in each dimension) matched exact block Hankel determinants, independently constructed ordinary grid Laplacian cofactors, grounded dual Laplacians and Chebyshev matrix evaluations. Five small grids also matched direct enumeration of their spanning trees.
- 108 additional parameterized dual checks with z=1,2,5 agree exactly.
- 15 values of the two-step shifted Hankel determinant match squared partial sums.
- All determinants are computed with fraction-free exact integer Bareiss elimination. No floating-point numerical match is used.

### 6. Literature and novelty

The A052179 entry already lists the walk recurrence, tridiagonal transfer matrix, and T T^T factorization of the A005572 Hankel matrix; A159764 lists inverse polynomials involving Chebyshev S. A116469 already gives the spanning-tree product/resultant. The block Hankel identity explicitly connecting these entries, the weighted deformation, and the two-shift specialization were not located in the inspected entries and targeted searches. They are rigorous consequences of known mathematics; global novelty is not claimed.

References:
- https://oeis.org/A052179 (triangle, transfer matrix)
- https://oeis.org/A005572 (walk returns, Hankel factorization)
- https://oeis.org/A159764 (inverse Chebyshev triangle)
- https://oeis.org/A116469 (rectangular-grid spanning trees; Kreweras' product)
- https://oeis.org/A001353 (ladder-tree count)
- J. Cigler and C. Krattenthaler, work on Hankel determinants of linear combinations of moments of orthogonal polynomials: https://homepage.univie.ac.at/johann.cigler/preprints/cigldet2.pdf
- G. Kreweras, Complexité et circuits Eulériens dans les sommes tensorielles de graphes, J. Combin. Theory B 24 (1978), 202–212, https://doi.org/10.1016/0095-8956(78)90021-7.

Discovery provenance: the engine recovered a catalogue model from the prefix, whereas the timed DSL translation, block matrix construction, and proofs are mathematical post-processing. The case was selected from the prior benchmark evidence, not a clean holdout. This investigation was originally released as a standalone supplement and is now incorporated in Appendix D.

### 7. Reproduction

Use the existing GSDSL_Basic source archive and historical OEIS_easy.txt dataset. The b-files are downloaded from OEIS rather than redistributed.

```sh
python run.py --basic /path/to/GSDSL_Basic --data /path/to/OEIS_easy.txt --out .
curl -fL https://oeis.org/A052179/b052179.txt -o b052179.txt
curl -fL https://oeis.org/A005572/b005572.txt -o b005572.txt
curl -fL https://oeis.org/A116469/b116469.txt -o b116469.txt
python verify.py --basic /path/to/GSDSL_Basic --out . --bfiles .
```
