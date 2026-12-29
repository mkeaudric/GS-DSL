# GS-DSL Stage 8.7 — counterexample-guided program induction

This release extends the final 8.6E synthesizer/compiler. **No grammar syntax,
parser, base interpreter, pretrained policy, or OEIS formula lookup changed.**
All new candidates must compile to the existing register-graph IR or an
existing fixed-stride/transform View, serialize, parse, and execute the complete
observed prefix plus ten outputs. They are checked against observed terms only
inside synthesis, never against the unseen benchmark suffix. The benchmark
evaluates the suffix afterward. Finite continuation correctness does not imply
that the unknown infinite sequence definition has been recovered.

## A — Prefix-shape failure audit and allocation

`audit87.py` groups outcomes using prefix-only shape descriptors (binary,
strictly increasing, small alphabet, nonnegative-other, signed-other),
separating no candidate, wrong continuation generated, selection gap,
and correct. These groups are observational, not true OEIS formula labels.

`stage87.py` runs the actual Stage 8.6E, then its new lanes. Adaptive allocation
always attempts cheap prime-power and triangle lanes. Binary lane is eligible
when no prior candidate or two distinct observed values (only runs for binary).
Filter lane is eligible when no incumbent or strictly increasing observations
have a gap above 48. Conditional, recursive, and warm-up searches run when
there is no incumbent. No correctness label is available in this decision
and incumbent existence is not proof of correctness. `--policy all` enables
every lane subject to each lane's own domain constraints. Primary top-1
selection preserves the prior incumbent if present, otherwise picks a new
minimum structural-description-cost candidate. Global minimum MDL across the
union is reported as an exploratory live ablation; forecast-equivalent programs
are deduplicated. The preserved incumbent policy guarantees no losses in
paired top-1 continuation by construction, not better ranking.

## B — Counterexample-guided synthesis

`cegis87.py` enumerates exact affine/sparse updates for register-window
recurrences of order 1--3. Enumerated partitions include residue of level or
register q=2..5, arithmetic properties and simple thresholds. Each branch
must have >=4 observed transitions; at most 18 distinct observed partitions
per order. A candidate affine expression is fit on four spread active rows,
verified against all branch rows, and refined by an actual mismatching
observed row. Up to six refinement rounds; optional sparse pair fallback on
>=7 examples. Register grammar vectors are precomputed on the whole prefix;
they may reject domain-invalid expressions before refinement. This is a
bounded supervised CEGIS-style algorithm, not an SMT solver or a proof of
universal correctness. For a branch guard P_i and update U_i, graph edges
implement

    s_(n+1) = U_i(s_n,n) if P_i(s_n,n)=1.

Guards partition the input domain by construction (residue class or predicate
and negation); each branch update must be in domain for every encountered
state. Missing or unrepresented branches are not extrapolated.

`filter87.py` additionally builds truth masks of bounded arithmetic
predicates on the full observed integer interval (positives are the
observed values, negatives are skipped integers). Atomic masks may use
full-prefix label-informed residue-membership features and keep one
minimum-cost alias per full mask. Starting with four spread positive
and negative examples, the Boolean search ranks masks by active example
error then cost, makes bounded AND/OR compositions, tests the complete
truth mask, adds one false positive and/or false negative counterexample,
and retries (<=9 rounds, beam 64 under adaptive hard cases). Fast path
for exact atomic masks and periodic filters. The Boolean search is
bounded and not complete; full-prefix features and observational aliases
mean this is not a pure oracle-only CEGIS implementation.

A binary characteristic sequence is induced similarly on index intervals
with candidate offsets 0,1,2,3, affine mapping from Boolean 0/1 to the two
observed values. Offsets are not taken from OEIS metadata.

## C — Typed recursive composition

`recursive87.py` implements graph-only recursive subproblems with memoized
(prefix, remaining depth, root flag) keys. Direct exact affine atoms and
small recurrences form leaves; bounded pair composition is a leaf
fallback. The recursion tries phase decomposition q=2,3,4 with >=6
terms per phase, integer pointwise square inversion, and anchored
division/subtraction. Product children must be synchronous range-free
graphs; an affine sum accepts arbitrary graphs. A residual branch is
ranked by observed bit cost; <=3 distinct anchors per operation.
The recursive search depth budget is 2 (pair leaf construction can yield
a reported tree depth greater than 2); <=24 uncached calls, width 3.
It can find a phase whose children are both composite programs, rather
than merely selecting independent primitive atoms. It is not arbitrary
higher-order DSL, exhaustive expression-tree enumeration or arbitrary
nested View composition.

A separate finite warm-up lane tries transient lengths 1,2 or the exact
observed leading-zero run of length <=8, with >=10 observations remaining
after the transient. Delayed seeds and level substitution n -> n-k make
the child execute in its local time coordinate. It also tries a root Euler
inverse with warm-up prefix (e.g. a sentinel at coefficient zero followed
by a shifted prime sequence) and verifies forward reconstruction.
All encoded initial values count toward the source cost.

## D — Arithmetic, filter, and array reconstruction

### D1. Compact bounded successor

For increasing input, a predicate P is fit to the observed interval.
The intended next term is

    x_(n+1) = min { y > x_n : P(y)=1 }.

A fixed-stride View samples at levels t=0,s,2s,... .
A holding state H stores the accepted integer. At a stride boundary,
scan the next b=4 integers with mutually exclusive first-match guards
P(x+j) AND product_(k<j)(1-P(x+k)). If none match, advance the search
state S by b; repeat each microstep. After first match, hold the result
until the next boundary. The number of encoded edges is independent of
the total search bound B=s*b (O(b^2) guard expression occurrences).
The old first-match unrolling had a quadratic number of predicate
occurrences in B and a hard limit 48. Default bound here is
min(400,max(32,3*max_observed_gap)), rounded up to a block multiple
with stride <=100, and admission requires observed max gap <=240,
integer interval ending <=4500, positive input. Physical execution
cost still grows with B. The liveness checker independently re-observes
H as one, all other states zero, at sampled boundaries. If no match by
a boundary, candidate is rejected, not treated as a numeric zero.
This validates the observed+10 horizon, not unbounded future termination.
Periodic residue-class membership can instead compile directly into a
cycle of gaps, requiring >=2 full period lengths of interval and
period <=128, <=32 accepted residue classes.

### D2. Multiplicative prime-power induction

For a multiplicative arithmetic function,

    f(n) = product_(p^e || n) local(p,e,p^e).

Infer an exact local expression from observed prime powers, check
multiplicativity whenever coprime factors are both observed, then
validate every observed term by explicit factorization. Use offsets 1..4,
at least six prime-power observations and three composite (multi-prime)
observations. At offset 1, scale by nonzero f(1) only when all terms are
divisible by it. Constants, affine and sparse combinations of integer
features of prime p, exponent e, prime power z, and their quotients
are allowed (bounded grammar, up to six valid proposals).
Compile factorization with existing state registers tracking
(n, remaining, trial divisor, exponent, prime power, accumulator).
A deterministic trial division microstep either divides or advances
trial divisor, multiplies a completed prime-power factor into accumulator,
or finishes the remaining prime. H holds completed result for fixed
stride 80. Signed and zero local factors are supported. The same
separate liveness certificate detects unfinished factorization even
when the numerical function can output zero. This does not supply an
unbounded factorization guarantee at large n.

### D3. Flattened triangular arrays

For row-major triangle r=0,1,... and c=0..r, infer a reset value
at each row start and a within-row adjacent ratio

    a(r,c+1) = a(r,c) * P(r,c) / Q(r,c)

by indexing normalized homogeneous products of observed values and bounded
linear-factor products of row/column coordinates. Integral ratio updates
are verified by execution. A single graph holds row, column and value;
one guard advances the cell, the complementary guard resets to the first
entry of row r+1. At least four row starts and six nonzero ratio constraints;
reset is constant, affine or a small power feature. This is not generic
two-dimensional array induction and does not add a binomial opcode.

## E — Benchmark and reproducibility

Original user-supplied `OEIS_easy.txt` (10,000 unique IDs, SHA256
`77b1a4d202e1e3bd489fbc2b860be4b9b1c1d438e83094ebe1137d153fc0f98e`),
not bundled. Python 3.10+; from extracted directory:

```bash
pip install -r requirements.txt
python -m unittest discover
python stage87.py 1 1 1 1 2 3 1 3 6 10 1 4 10 20 35 --new-only --save result.gs
python benchmark87.py ../OEIS_easy.txt --mode fresh --sample 100 --workers 7 --output fresh87_reproduce.jsonl
python benchmark87.py ../OEIS_easy.txt --mode synthetic --workers 3 --output synthetic87_reproduce.jsonl
python benchmark87.py ../OEIS_easy.txt --mode development --sample 50 --workers 2 --output development87_reproduce.jsonl
python benchmark87.py ../OEIS_easy.txt --mode development --sample 50 --workers 2 --policy all --output development87_all_reproduce.jsonl
python audit87.py ../OEIS_easy.txt fresh86e.jsonl fresh87.jsonl --output audit87_reproduce.json
```

Fresh seed 8707 excludes recorded prior training/validation/test/development
IDs including fresh86e IDs and exact first-15 prefix matches. Similar
sequence families may still cross splits. Fresh and synthetic modes
execute both systems live; development modes replay saved 8.6E top/oracle
and execute only Stage 8.7. Earlier full forecast union is not saved in
the historical record, so live global-MDL comparison is not reconstructed
from replay. Union oracle is exact OR of prior saved oracle and any new
candidate correct on suffix. No published TM-OEIS Symbolic or full
10,000-ID benchmark equivalence claim.

Metrics: Next1 = exact first unseen value; Next10 = exact all 10 values;
Coverage = any top candidate; Oracle = at least one retained correct
10-value continuation. This is numeric prediction, not proof of symbolic
equivalence.

## Final measured results

176 unit tests passed (155 inherited + 21 new). Inherited tests print
ResourceWarnings for unclosed historical result files; no failures.
All 100 fresh IDs, 40 synthetic IDs (all 40 sequences distinct), and
50 prior fresh86e development IDs completed both prefix lengths. Adaptive
and all-lane policies were compared on the same 100 replay tasks.
There are 480 prefix tasks across four runs, 280 live paired tasks and
200 development replay tasks. The final new candidate artifacts were
reparsed and independently replayed against their observed prefix and
stored forecasts.

| Dataset / prefix | n | 8.6E Next1 | 8.7 Next1 | 8.6E Next10 | 8.7 Next10 | 8.6E oracle | 8.7 oracle |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fresh OEIS / 15 | 100 | 39 | 48 | 35 | 41 | 38 | 44 |
| Fresh OEIS / 25 | 100 | 38 | 49 | 37 | 47 | 38 | 48 |
| Synthetic / 15 | 40 | 11 | 28 | 8 | 25 | 8 | 25 |
| Synthetic / 25 | 40 | 9 | 32 | 8 | 28 | 8 | 29 |
| Development replay / 15 | 50 | 18 | 23 | 13 | 15 | 15 | 17 |
| Development replay / 25 | 50 | 16 | 22 | 15 | 16 | 15 | 16 |

The two fresh prefix lengths share IDs, so their tasks are not independent.
Stage 8.6E's performance here differs from its previous held-out sample;
the comparison is paired within this new sample, not across samples.
There are 6 and 10 additional correct oracle continuations at 15 and 25,
all selected correctly by the incumbent-preserving policy (no losses
by construction). No population-level significance or published
leaderboard claim.

Targeted synthetic Next10, four cases per family:

| Mechanism | 15: old -> new | 25: old -> new |
|---|---:|---:|
| large-gap prime filter | 0 -> 2 | 0 -> 2 |
| Boolean filter | 0 -> 3 | 0 -> 3 |
| periodic filter | 4 -> 4 | 4 -> 4 |
| binary indicator | 0 -> 0 | 0 -> 1 |
| multiplicative prime-power | 0 -> 4 | 0 -> 4 |
| triangular arrays | 0 -> 4 | 0 -> 4 |
| conditional | 4 -> 4 | 4 -> 4 |
| recursive composite phases | 0 -> 0 | 0 -> 2 |
| Euler GF with initial transient | 0 -> 4 | 0 -> 4 |
| random | 0 -> 0 | 0 -> 0 |

All random controls abstained. Periodic and conditional controls were
already solved by 8.6E, so these are not evidence of incremental
recovery in those families; real OEIS conditional gains are more
informative. Two large-filter sequences exceed the 240 maximum observed
gap on the 25-prefix admission rule. The binary and recursive lanes
remain far from complete. On one 25-prefix Boolean control a correct
candidate is present but an incorrect top was selected (oracle 4/4
vs top 3/4). The targeted dataset tests the implemented mechanisms,
not general OEIS accuracy.

### Fresh examples of successful program induction

- **A059481** (15 and 25 terms): inferred triangular graph with reset 1,
  row coordinates r,c, and exact ratio (r+c)/(c+1). For rows r>=1 this
  is the explicit binomial expression C(r+c-1,c); row 0 contains 1.
  At prefix 25 next ten [126,252,462,1,7,28,84,210,462,924] correct.
  Structural description 250 bits; Stage 8.6E abstained.
- **A028326** (both): inferred triangle with reset 2 and adjacent ratio
  (r-c)/(c+1), i.e. double Pascal coefficients 2*C(r,c).
  266 structural bits. At 25 next ten [30,12,2,2,14,42,70,70,42,14].
- **A045409** (both): compact selector graph with predicate tau(x)=2
  AND sigma(x) mod 7 > 3. For positive x, equivalent to x prime and
  (x+1) mod 7 > 3. At 25 next ten [229,241,257,263,269,271,277,283,311,313].
  Filter source is still large (6976 structural bits at prefix 25) from
  repeated Boolean expressions; compiled scan avoids the old bound of 48.
- **A036044** (25): recursive phase-tree (760 structural bits) with
  separate combinations of binary digit reversal in the two phases;
  next ten [12,20,4,24,8,16,0,62,30,46] correct.
- **A040807, A040298, A040279, A040690** (25): correct 10-term continuation
  from conditional register induction. These are finite observed
  successes, and some inferred coefficients may be spurious outside
  the evaluated horizon.

Oracle gains by retained family on fresh: prefix 15 = triangle 2,
scan filter 4; prefix 25 = triangle 2, scan filter 3, conditional 4,
phase tree 1. No incremental fresh gain from multiplicative or
binary lane, despite targeted synthetic results. Retained family
labels can undercount observational aliases.

### Diagnostic and compute

Fresh coverage: 49 -> 62 (15), 39 -> 57 (25). Fresh after extension
failure counts 15: no candidate 38, wrong generated 18, selection gap
3, correct 41; 25: no candidate 43, wrong generated 9, selection gap 1,
correct 47. Global minimum MDL ablation Next10 41/48 vs primary 41/47.
Fresh 8.7-only Next10 8/12. Selection not solved.

Fresh accumulated baseline task seconds 711.74, Stage 8.7 new lane
seconds 552.57, combined 1264.31 (1.78x baseline). Concurrent fresh wall
183.06s; multiple benchmark modes and tests ran concurrently, so not
an isolated throughput comparison. 16 marginal correct Next10 oracle
tasks / 552.57s = ~0.029 per additional accumulated task second.
Filter 295.71s, recursive 236.70s dominate, followed by conditional
11.19s, transient 4.56s, triangle 2.92s, binary 0.93s, multiplica-
tive 0.54s. Thus filter and recursive lanes account for ~96% new-lane
time. CEGIS tracked 285 Boolean iterations, 489 Boolean counterexamples,
10,316 affine iterations, 1,059 affine counterexamples, 2,571
recursive calls and 112 tree-cache hits on the new fresh sample.
152 program occurrences passed execution before forecast dedup
(54 new unique forecast representatives counted per task).

Development allocation comparison, same 50 IDs and two prefix lengths:

| Policy | Next10 15/25 | Oracle 15/25 | Sum added task seconds |
|---|---:|---:|---:|
| Adaptive | 15/16 | 17/16 | 294.44 |
| All lanes | 15/16 | 17/16 | 317.58 |

The oracle flag agrees for all 100 tasks. Adaptive generates fewer
alternatives and spent ~7.3% less aggregate added task time, but
timing is not isolated (25-prefix adaptive was slightly slower).
No universal speedup or oracle-preservation guarantee: skipping
lanes when an incumbent exists can miss valid alternatives on other
sequences. Full benchmark of 10,000 IDs has not been run.

## Remaining research directions

The independent fresh result is stronger than 8.6E's paired result
on its earlier sample, but 43% of the 25-prefix fresh set still
abstains and another 9% generates no correct continuation. Do not
generalize targeted synthetic performance. The current grammar
is bounded, has no general hidden-state inverse or unbounded
recursion, and does not prove formula identity. Fixed-stride
scan and factorization can exhaust their budget on longer sequences;
the per-candidate liveness check only verifies the evaluated horizon.
CEGIS is limited by feature/partition coverage and pruning. Generic
Boolean synthesis is expensive and can fit short observations
spuriously. For the next stage, improve typed arithmetic/state
reconstruction, make predicate search masks/cost execution more
efficient and reduce recursive residual queries. A separate true
symbolic-equivalence audit on reference formulas and a larger clean
numeric evaluation should precede a publication-quality claim.
