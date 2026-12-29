# GS-DSL Basic — audit of the TM-OEIS data and a structural observation on A059366

## 1. Data provenance and experiment scope

- Original benchmark: S. d'Ascoli, P.-A. Kamienny, G. Lample and F. Charton, *Deep Symbolic Regression for Recurrent Sequences*, ICML 2022, §4.1, Table 7: https://proceedings.mlr.press/v162/d-ascoli22a/d-ascoli22a.pdf .
- B. Gec et al., *Discovery of Exact Equations for Integer Sequences*, Mathematics 2024, §4.7: https://www.mdpi.com/2227-7390/12/23/3745 . Comparison on the same 10,000 sequences; original model implementation reported unavailable.
- B. Gec et al., *Discovery of Exact Equations via Computing the Gröbner Basis*, Machine Learning (2026), §4.4: https://doi.org/10.1007/s10994-026-07112-z . Explicitly identifies the 10,000-sequence dataset as provided by d'Ascoli et al., and the preceding Diofantos experiment as using the same protocol.
- Historical Diofantos source: https://raw.githubusercontent.com/B0Gec/Diofantos/oeis/julia/urb-and-dasco/OEIS_easy.txt .
- GitHub API reports the last commit touching that file on the branch as `ef3c427bce1d7785302b6859105509ebd638be33` (commit message: "moving results and adding the d'Ascoli's"). Pinned file: https://raw.githubusercontent.com/B0Gec/Diofantos/ef3c427bce1d7785302b6859105509ebd638be33/julia/urb-and-dasco/OEIS_easy.txt .

The file obtained directly from the historical upstream on this turn and the copy in the GS-DSL 9F package are byte-identical. See `dataset_audit.json` (10,000 distinct IDs, each at least 38 terms). We have not separately obtained a file or hash directly from the original ICML authors; the identification is based on the byte comparison against the documented successor's data and their explicit attribution. Do not reconstruct a list of current "easy" OEIS entries: it would not necessarily reproduce the historical benchmark.

Table 7 (published accuracy in percent, relative error tolerance 1e-10):

| Model | 15→1 | 15→10 | 25→1 | 25→10 |
|---|---:|---:|---:|---:|
| TM-OEIS Numeric | 53.1 | 27.4 | 54.9 | 29.5 |
| TM-OEIS Symbolic | 33.4 | 19.2 | 34.5 | 21.3 |

Run 20,000 queries on 10,000 IDs, producing a block of ten once for each prefix length. For comparison, use relative error <= 1e-10 across the requested block, as well as exact-match accuracy. The GS-DSL 9F runner requires exact match at a zero target; the original reference's zero convention is unverified. Count failures in the denominator. The 10A–10E results in the current paper are evaluated on 7,008 IDs, excluding 2,720 development IDs and 272 same-prefix aliases. The all-identifier evaluation on this historically exposed benchmark is descriptive, not independent validation. In particular, the existing `benchmark_full.py` runs 9F, while the archived 10E replay requires the old 9F results digest and frozen scope. Do not spend three days on a new 9F run expecting the archive to automatically deliver full 10E results. A new full-benchmark driver or a controlled replay of the old results is needed. No such driver or completed 10E score is claimed in this supplement.

## 2. Discovery run

OEIS A059366: https://oeis.org/A059366 ; full internal entry checked at https://oeis.org/A059366/internal (entry revision #63 dated 2024-04-14), b-file at https://oeis.org/A059366/b059366.txt . The ID was selected because the historical stage 10D output had a structural model, not as an independent benchmark sample.

Using the unmodified Stage 10D engine embedded in the current Basic source, `run.py` sent only a prefix of 25 values to `engine.search` (not the OEIS ID, description, or suffix). It obtained one matching stored trace and the affine_triangle rule (-1,2,-2,-1,0,2). The native compiler emitted `inferred.gs`; the original parser reproduced all 35 terms and the selector of 10E retained the prediction. All 43 terms in the historical file matched runtime execution.

The inferred weight graph simplifies to edges (n,k) → (n+1,k) of weight 2(n-k)+1, and (n,k) → (n+1,k+1) of weight 2k+1, beginning with multiplicity one at (0,0). The aggregate weight satisfies

    T(n+1,k) = (2(n-k)+1) T(n,k) + (2k-1) T(n,k-1)

with zero outside 0≤k≤n. The recurrence/closed form are already known: the OEIS entry includes equivalent forms, and Giraudo's *Colored operads, series on colored operads, and combinatorial generating systems* gives a recurrence for A059366 via a different interpretation. Eulerian recurrence literature also includes it; see https://algo.stat.sinica.edu.tw/hk/files/2019/10/adt-eulerian-rr-3.pdf .

## 3. Observation: a graph-theoretic combinatorial interpretation and refinement

Fix a perfect matching F on 2n labelled vertices. For each perfect matching M on those vertices, form the two-edge-colored multigraph F union M, keeping both parallel edges where the matchings coincide. Every connected component is an alternating even cycle (possibly length two). Color each whole component red or blue, independently. Let k count the edges of F in red components. Then the count is T(n,k).

Proof, directly: choose the k edges of F belonging to red components, then match their 2k endpoints among themselves and match the remaining 2(n-k) endpoints among themselves. The count is

    T(n,k) = binom(n,k) (2k-1)!! (2(n-k)-1)!!

with (-1)!!=1. This equals the OEIS expression (n!/2^n)*binom(2k,k)*binom(2n-2k,n-k).

Proof, by graph transitions: append a pair of vertices of F. A new red pair can form a length-two red cycle (one option) or splice into one of the k red M-edges in either orientation (2k options); similarly a blue pair has 1+2(n-k) possibilities. Deleting the new pair is the inverse: if it is not an isolated double edge, join its two former M-neighbors with a single M-edge; the component color stays unchanged. Thus the construction grows by exactly the two weights of the inferred GS-DSL graph.

Refine further: let u mark the number of red cycles and v mark the number of blue cycles, and use the polynomial P(n,k;u,v) summing u^i v^j over the objects above. The singleton-creation transitions carry u or v, while splicing does not change the cycle count. The weighted recurrence is

    P(n+1,k) = (v+2(n-k)) P(n,k) + (u+2(k-1)) P(n,k-1).

The closed form is

    P(n,k;u,v) = binom(n,k) product_{h=0}^{k-1}(u+2h)
                                   product_{h=0}^{n-k-1}(v+2h).

Indeed the polynomial for a matching over a fixed block of m pairs with each cycle marked by x multiplies by x+2m when a pair is added, by the same reversible growth rule. Choosing the red subset separates the two matching counts. Empty products are 1. At u=v=1, P(n,k)=T(n,k).

Writing c(m,l) for unsigned Stirling numbers of the first kind gives the joint coefficient identity

    [u^i v^j] P(n,k;u,v) = binom(n,k) 2^(n-i-j) c(k,i) c(n-k,j)

for in-range i,j; zero outside. For example P(2,1;u,v)=2uv, P(2,2;u,v)=u(u+2).
Summing over k and counting total cycle colors in the unpartitioned matching gives

    sum_{k=0}^n P(n,k;u,v) = product_{h=0}^{n-1}(u+v+2h).

This is equivalent to the rising-factorial Vandermonde identity. At u=v=1 it recovers the known row sum 2^n n!.

The b-file has 1,326 terms with indices 0–1325, all equalling the formula. An independent exhaustive enumeration of all matchings and cycle colorings for n=0..6 checked all coefficients (50,363 colored objects). The refined timed DSL `cycle_refined.gs` reproduces 66 flattened terms, while 16 joint coefficient readouts for i,j in 0..3 checked a total of 720 values against the closed form. See `verification.json`.

Novelty qualification: the graph interpretation and this explicit joint refinement were not found in the complete consulted A059366 entry or in targeted web searches for A059366 and perfect matchings/cycles/Stirling. The closed form, recurrence, arcsine law and row sum are not new. A globally novel mathematical result is not established; the matching construction is a natural combinatorial reinterpretation and may exist in literature on matching cycles, urns, or related models. The discovery of the affine program is automated, whereas the matching interpretation, cycle marking and proof are derived by mathematical reasoning informed by that program. This is a case study, not an independent measure of model generalization.

## 4. Reproduction

Requirements: Python and dependencies of the extracted GSDSL_Basic_Source.zip. Keep paths to the extracted Basic directory and historical dataset. This supplement includes code and outputs but does not redistribute the OEIS dataset or b-file.

```sh
curl -L 'https://raw.githubusercontent.com/B0Gec/Diofantos/oeis/julia/urb-and-dasco/OEIS_easy.txt' -o upstream.txt
python audit_dataset.py /path/to/OEIS_easy.txt upstream.txt
python run.py --basic /path/to/GSDSL_Basic --data /path/to/OEIS_easy.txt --out run
curl -L 'https://oeis.org/A059366/b059366.txt' -o b059366.txt
python verify.py --basic /path/to/GSDSL_Basic --out checked --bfile b059366.txt
```

Potential OEIS comment for review before submission (do not claim global novelty): "T(n,k) counts pairs of a perfect matching M of 2n labelled vertices and a coloring of the alternating cycles in F union M with two colors, where F is any fixed perfect matching, such that k edges of F belong to the first color. A double edge is treated as a cycle. Choose k fixed pairs for the first color and then match the two color classes independently."
