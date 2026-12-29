# GS-DSL 8.8 — structural induction and affine semantic certificates

Experimental extension of Stage 8.7. The parser, IR, interpreter, primitive DSL operations, and trained policies are unchanged. New candidates execute the full observed prefix plus ten forecasts through the existing serialized DSL. The test suffix is not passed to synthesis. Old incumbents are retained whenever available, so top-1 regressions cannot occur by construction on the paired evaluation. This also means the evaluation does not measure a new ranking algorithm.

## New structural lanes

- Lattice search: triangular rows starting at 0, 1 or 2, rectangular widths 2..6 with row origins 0 or 1, and tetrahedral layers starting at 0 or 1. Enumerate coordinates via integer registers and mutually exclusive guards. Fit observations using coordinate monomials through degree 3, bounded arithmetic primitives, and one or two features plus intercept. Exact two-feature fit solves two independent equations by integer determinants and checks the whole prefix. Coefficient numerator magnitude <=128, denominator <=16, intercept numerator magnitude <=10000. One vector alias in the general two-feature fallback; at most four expressions per shape, ten globally. No arbitrary-dimensional lattice inference.
- Additive arithmetic: learn `f(n)=b+sum_{p^e || n} F(p,e,p^e)` from prime-power observations (offsets 1..4, b=f(1) at offset 1, otherwise 0). Check the additive identities and full observed sequence. Reuse 8.7's trial-division graph with additive accumulator. Fixed stride 80; explicit liveness check rejects exhausted factorization. This complements but does not replace multiplicative search.
- Composition: when no incumbent and no direct structural candidate, choose two latent prefixes by bit length from five inverse transformations; apply the new lattice/additive leaves and reconstruct using existing View. Bounded root composition only, not a general recursive graph grammar.

## Affine-moment equivalence theorem

For unguarded constant nonnegative integer multiplicity edges with positive fixed delays and consistent register arities, all register updates and observations must be total affine integer expressions of the source registers and global level. The checker conservatively recognizes affine add/mul by constants and exact division whose coefficients are all divisible by the constant denominator. For state s with r_s registers, store token count C_s, register sums X_s, and sum T_s of the scheduled level over its tokens. For a delay-d edge with weight w and update x'=Ax+bn+c, the contributions at the destination are

    C' = w C_s
    X' = w(A X_s + b T_s + c C_s)
    T' = w(T_s + d C_s).

Each pending delay bucket adds a block of these moments. With maximum delay D a time-independent linear realization of dimension at most D*sum_s(r_s+2) follows; the observation is a linear functional on moments. Stride sampling uses M^stride, binomial:c uses M+cI, and cumulative sum or anchored difference needs at most one extra dimension per transform. For two such graphs, compare the first d1+d2 terms: the difference is a linear realization of dimension at most d1+d2, so Cayley-Hamilton proves all terms equal if these vanish. Otherwise an explicit mismatching index disproves equality. Cap 128 total dimensions. Structural identical IR is a separate identity. Outside the fragment or on resource failure return unknown, not an equivalence claim. The proof is for ideal integer semantics; finite interpreter memory and bit limits are not semantic identities. Not formalized in Lean. This construction uses standard linear systems and Cayley-Hamilton, no novelty claim.

Audit compares up to 32 lowest-cost distinct program texts grouped by their next-ten forecast; certified pairs are counted, not treated as independent evidence. It is not an exhaustive semantic quotient. Replay has only the stored 8.7 new candidates plus incumbent, not the entire previous version space. Live has the available union, already forecast-deduplicated by older layers.

## Results (final revision)

- 100 IDs from 8.7 regression: 200 paired trials; 15 terms: next1 48, next10 41, oracle10 44, coverage 62 (all unchanged); 25 terms: next1 49, next10 47, oracle10 48, coverage 57 (all unchanged). New-only lane predicts 7/100 correctly per prefix, already covered by 8.7. Additional accumulated duration 43.3732 s; historical 8.7 durations are not controlled timing comparisons.
- Pilot first revision: 37/40 planned live trials completed before timeout, no gains. Recorded separately; no pilot IDs included in final fresh manifest. Improved two-coefficient exact search after synthetic diagnosis. Do not aggregate pilot and final.
- Final fresh sample: 12 IDs, 24/24 live trials (checkpoint resumed). Prefix 15: next1 5/12, next10 3/12, oracle10 3/12, coverage 5/12. Prefix 25: next1 4/12, next10 2/12, oracle10 2/12, coverage 4/12. Identical scores to 8.7. 4 certified pair merges in capped audit. No independent gain.
- Targeted diagnostic: 24 synthetic sequences, 4 per family (rectangle, triangle, tetrahedron, additive, composed tetrahedron with prefix sum, random controls). New module only 20/24 exact Next-10 and oracle per prefix; 4/4 random controls abstain. These are development-targeted examples, not comparison against a live 8.7 synthetic baseline.
- 31 tests in test_stage87 and test_stage88 passed; 10 new. Complete inherited suite was attempted but interrupted at the time limit, so do not claim all 186 tests passed.
- Full 10,000 hybrid benchmark, matched TM-OEIS model run, comprehensive symbolic equivalence against ground truth, and acceleration of Boolean/recursive search remain incomplete. No neural retraining or syntax change. The new lane is experimental and increases work.

## Reproduction

Extract the archive, place OEIS_easy.txt adjacent to the project directory, install requirements. From project directory:

```
python -m unittest test_stage87 test_stage88
python synthetic88.py
python stage88.py --new-only 1 1 1 1 1 3 3 1 5 5 1 9 9 9 1 13 13 13 13 1 17 17 17 17 17
python gsdsl_stage7c2.py --run example88.gs --terms 35
python benchmark88.py ../OEIS_easy.txt --mode replay --output replay88.jsonl --workers 4
python benchmark88.py ../OEIS_easy.txt --mode fresh --sample 12 --output fresh88.jsonl --workers 4
```

The CLI example is an arbitrary input; use example88.gs for a verified generated program. Benchmark runner saves manifest and checkpoint; avoid concurrent writers, keep dataset/config fixed. For fresh reruns reuse stored output and manifest or remove both; sampling excludes known earlier manifests including pilot. Results depend on the exact archived code and dataset SHA-256. For tolerant scores use max per-term relative error <=1e-10, with target zero requiring exact zero. This matches the nonzero-target equation in d'Ascoli et al. (ICML 2022) Eq. 1; zero convention explicitly chosen here. All exact/tolerant counts coincide on the evaluated samples. Published Table 7 scores are not same-ID comparisons.
