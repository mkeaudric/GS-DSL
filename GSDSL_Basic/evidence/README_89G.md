# GS-DSL 8.9G — generalized graph and generating-tree induction

Continuation of Stage 8.9 Extended. The existing syntax, parser, interpreter and ranking policy are preserved. All candidates are executable GS-DSL programs and must match every observed integer exactly. Old incumbents are preserved. All inference is from numeric prefixes; no OEIS IDs or hidden target terms enter candidate generation.

## 1. What can and cannot be completed

### Finite homogeneous weighted graphs: mathematical existence and conditional sequence recovery

Consider any finite graph with nonnegative integer edge multiplicities, fixed positive integer delays, integer initial populations and constant integer observation weights. With k states and maximum delay Δ, a state history of length Δ gives a row vector of dimension at most D=kΔ, with an integer nonnegative homogeneous matrix B. The scalar observation is a constant integer linear functional, so by Cayley-Hamilton its sequence satisfies a monic integer recurrence of order at most D.

The minimal monic rational annihilator divides the characteristic polynomial over Q (apply polynomial division and minimality). By Gauss's lemma it too has integer coefficients. Therefore a finite graph sequence can be represented by an integer companion recurrence, including cases with signed observations.

For an inferred monic integer recurrence of order d, define the signed companion matrix A by x_(n+1)=x_n A, where x_n=(a_n,...,a_(n+d-1)). Write A=P-Q with P=max(A,0) and Q=max(-A,0), entrywise. Construct:

    B = [[P,Q],[Q,P]]
    D = [[I],[-I]]
    u = (max(x_0,0),max(-x_0,0))
    w = D e_0

Then B D = D A, u D = x_0, and u B^n w = x_0 A^n e_0 = a_n for every n by induction. This is an exact nonnegative-population graph with a possibly signed observation, of size at most 2d. If A and x_0 are nonnegative use the d-state realization instead. The construction does not necessarily give a nonnegative observation or the minimum positive dimension, and cannot identify the original topology.

Recovery theorem under a known source dimension bound: if the true source has a finite homogeneous lift of dimension at most D and a candidate recurrence of order d<=D matches at least D+d initial terms, their difference has a direct-sum linear representation of dimension <=D+d. Cayley-Hamilton implies equality for all n. In particular 2D terms suffice to distinguish scalar sequences within that fixed dimension bound (with exact arithmetic); identifying the minimum recurrence can use rank/nullspace of a Hankel matrix. The implementation requires three surplus equations (m>=2d+3), order<=12, 15..128 input terms, <=512-bit input terms and normal GS-DSL interpreter limits. It uses modular Berlekamp-Massey as a safe lower bound for integer recurrence order, then exact rational RREF and integer coefficient acceptance. The known bound must be supplied from domain knowledge to turn this conditional theorem into a statement about the unknown source. The checker certifies equality to the inferred recurrence, not the original unknown graph.

A finite sample never identifies all possible programs. For any fitting f(n), f(n)+c*product_(j=0)^(m-1)(n-j) agrees on indices 0..m-1 and differs at m when c!=0. Even all terms do not determine topology: one state emitting two copies of itself, and two states alternately emitting two copies of each other, produce identical counts 2^n. Guarded register-dependent graphs may produce sequences outside the finite homogeneous recurrence class. General automatic arbitrary graph/tree induction remains unbounded and cannot receive a universal finite-prefix correctness guarantee.

### Bounded generating-tree synthesis

A TreeSpec is a finite set of typed production slots (source, target, action), a root type and label. The concrete repertoire contains 13 actions including empty, stay, increment, reset, affine label-dependent multiplicities, ranges 0..k and 0..k+1, parity-dependent multiplicity, quadratic weight and guarded decrease. Several slots may share a source/target pair. DSL compilation uses ordinary registers, weights, guards and range binders.

The automatic 2-type grammar includes all four ordered pairs with 13 choices for each self slot and 12 nonempty choices for each cross slot, roots 0..2. The 3-type grammar is a directed cycle with optional self slots; six self and five cross choices, roots 0..1. Their 127,008 descriptions are generated from grammar alone, and indexed by the first seven normalized counts, with 98,418 distinct index keys. The default checks up to 512 descriptions in the matching bucket and retains up to eight different forecasts. The --exhaustive mode removes these limits.

A second exact search assigns production rows only when a type becomes active. It computes next-generation total contributions from each row option using integer label moments/counts, prunes using exact remaining min/max contribution bounds and checks every observed count. It supports any finite type count and specified finite slot menus, including repeated slots. When a type is not reached within the requested horizon, its unused rows cannot affect those forecasts; a representative is sufficient for sequence prediction. By induction on levels, every permitted assignment capable of matching the prefix is represented in an exhaustive run, modulo resource rejections and equivalence of unused rows. The automatic 4-type lane searches a directed cycle of four types with six self and five cross options and roots 0..1. It runs when no new 8.9G candidate was found (or in exhaustive mode). It examines at most 4,096 count-admissible row assignments and up to eight distinct forecasts by default. Total option checks are recorded separately. The lane only considers nondecreasing sequences because its cross productions always emit at least one child. The configurable search is not restricted to this topology or count property. The simulator bounds populations to 4,096 bits and configurations to 4,096; interpreter bounds also apply. Exhaustion is only complete over the specified finite grammar and allowed resources.

For arbitrary syntactic structures, template89g.py accepts a user-specified finite GS-DSL source template with finite hole domains. It enumerates the Cartesian product, parses each source, and checks exact prefix plus forecast horizon using the current interpreter. Multiple registers, types, delayed edges, guarded branches, range binders, and parallel productions are supported without grammar changes. This is complete enumeration of the supplied finite domain in uncapped mode (parse/resource failures are counted), not universal autonomous discovery of arbitrary DSL programs. The sample template uses two types, two registers and a parity guard, and tests all 27 assignments.

## 2. Benchmark: 10,000 TM-OEIS Easy sequences

Dataset SHA256: 77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e.
Replayed the exact archived Stage 8.9 Extended module incumbents and oracle flags. Actually executed new module on all 20,000 prefixes (15 and 25 terms), comparing integer exact match for next 1 and next 10 terms. Same IDs for both stages. The whole dataset includes previously seen development sequences, so this is not a separate final test split.

| Metric | 15 old | 15 89G | 25 old | 25 89G |
|---|---:|---:|---:|---:|
| Coverage | 1513 | 2222 | 1610 | 2997 |
| Next-1 | 1493 | 2174 | 1598 | 2946 |
| Next-10 | 1404 | 2018 | 1578 | 2810 |
| Oracle Next-10 | 1404 | 2018 | 1578 | 2810 |

Each denominator is 10,000. Additional hits: 614 and 1232; 606 and 1226 from integer-linear realization, 8 and 6 from typed 2-state trees. The 3- and 4-type methods add no selected new hits to this natural benchmark. 204/194 input tasks have truncated 2/3-type buckets. The final 4-type search was truncated on 14/9 input tasks. The module results do not establish accuracy of the full GS-DSL engine, or a performance comparison to the published TM-OEIS models. Existing earlier symbolic recurrence methods in the full engine overlap these hypotheses.

### Full-engine paired replay (archives; no full engine rerun)

| Samples | Old Next-10 at 15 | New | Old Next-10 at 25 | New |
|---|---:|---:|---:|---:|
| 100 prior regression IDs | 41 | 41 | 47 | 48 |
| 24 previously fresh IDs | 11 | 11 | 13 | 14 |

New exact IDs are A033076 (100-ID replay) and A002963 (24-ID replay), each with a discovered order-11 recurrence at input length 25. Oracle at 25: 48->49 and 13->14 respectively. No incumbent replacement. No new independent real-data split or full 10,000-run complete engine comparison is claimed.

### Fixed-seed targeted synthetic benchmark

104 unique sequences, two prefix lengths, 208 trials. Random selection within specified generating families; duplicate sequences rejected. The benchmark was generated for development, including four-type examples that motivated the improved pruning and budget, and is not a blind novel-family test. Controls include random signed prefixes. Each entry counts selected *cumulative standalone module* Next-10 hits, not full-engine outcomes.

| Family | N | 15 old | 15 89G | 25 old | 25 89G |
|---|---:|---:|---:|---:|---:|
| General finite weighted graph (3–10 states, signed observations) | 20 | 4 | 11 | 4 | 20 |
| Finite delayed graph (2–4 states, delays 1–3) | 12 | 5 | 12 | 5 | 12 |
| Two-type trees (in grammar) | 20 | 5 | 20 | 5 | 20 |
| Three-type trees (in grammar) | 20 | 0 | 20 | 0 | 20 |
| Four-type trees (in new cycle grammar) | 12 | 0 | 12 | 0 | 12 |
| Random controls | 20 | 0 | 0 | 0 | 0 |

All 84 structured examples correct with 25 input terms, all 20 random controls abstain. At 15 terms 75/84 structured examples correct. The earlier pre4 summary retained for reproducibility documents the four-type failures before adding row pruning. The final row-pruning results are in synthetic89g.json and .jsonl. No external ground-truth symbolic equivalence labels were used. For integer-linear candidates a separate exact intertwining checker verifies the model certificate against parsed DSL source. Tree candidates are execution-tested and finite-domain search claims are conditional; they do not prove the unknown combinatorial interpretation.

## 3. Reproduction

From the project directory, install requirements.txt, place OEIS_easy.txt in the parent directory and run:

```bash
python -m unittest test_stage87 test_stage88 test_stage88x test_stage89 test_stage89x test_stage89g
python benchmark89g.py ../OEIS_easy.txt
python synthetic89g.py
python stage89g.py --new-only 1 1 0 -1 -1 0 1 1 0 -1 -1 0 1 1 0
python stage89g.py --exhaustive 1 1 0 -1 -1 0 1 1 0 -1 -1 0 1 1 0
```

The full tests combined stages 8.7 to 8.9G: 82 passed. Earlier inherited suites were not rerun. The package keeps Stage 8.9 Extended code, previous baselines, final per-trial data, summaries, tests and sample template. 8.9G introduced no new language production. Stage 9A should start with formal homogeneous graph semantics, integer projection certificate checking, then guarded/register semantics and bounded synthesis soundness. Improvements in choosing among verified candidates and independent full-engine benchmarks are separate from formalization.
