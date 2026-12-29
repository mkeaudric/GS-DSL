# GS-DSL Stage 6E — Transform algebra and quotient search

Python standard library, no GPU. This is a bounded research prototype, not a global minimum program synthesizer or proof of the unknown source.

## Algebra
An ordinary linear transform is R(g,f)[A](z)=g(z) A(f(z)). Composition is (g,f)*(h,k)=(g*h(f), k(f)). Exact rational polynomials over Q are normalized by polynomial gcd, primitive integer coefficients, and denominator leading sign. Equality of (g,f) is necessary and sufficient for equality on all formal series (apply to 1 and z; g is nonzero). Euler and square are opaque ordered barriers. Equality of the resulting block keys is sufficient, not necessary, for equivalence of a mixed path. All elementary linear maps are invertible over integer formal series; constant coefficients are preserved. Square inversion is restricted to a positive nonzero square root constant; Euler uses the Stage 6D sentinel convention. No prefix-equality pruning: distinct operators may agree on a finite prefix.

Catalog dynamic programming retains the lexicographically first representative at each exact depth, then the shortest across depths. Appending a transform respects key equality. This enumerates all keys in the nine-operator dictionary up to the bound. Empty path replaces identity and is searched by the same base candidate generator. Exact latent-prefix caching shares inference work without merging distinct outer operators. Depth cap 4.

## Code cost and minimality
Cost = unary depth (d+1) + 4 bits per operator + Elias gamma(n+1) + 8n for UTF-8 base text of n bytes. This is a prefix-free string description length, not a formal decoder for arbitrary DSL programs, nor universal MDL. In best-only mode, lower bound 1+5d+1 and candidate length permit strict branch/candidate pruning; it need not preserve nonminimum predictions. Full mode preserves all predictions within the bounded catalog under the inherited generator and inverse domains. Ties in text ordering can differ across equivalent representations. Minimality is relative to this finite transform dictionary, depth, inherited heuristic base_candidates and supplied valid incumbents, integer prefix and integer prediction horizon. It is not global minimality, full grammar enumeration, or equivalence with the unknown target. Flag relative_minimum_certified is an algorithmic search-completion claim, not a standalone proof certificate; false if truncated or no candidate.

## Run
```
python -m unittest test_stage6 test_stage6d test_stage6e
python gsdsl_stage6e.py 1 1 2 3 5 8 13 21 34 55 89 144 --depth 2
python benchmark_stage6e.py --input 15 --raw --output composition15.json
python benchmark_stage6e.py pilot.txt --input 15 --raw --output pilot15.json
python benchmark_stage6e.py OEIS_easy.txt --input 25 --offset 0 --limit 100 --output batch000.json
```
Use different output filenames for each batch. Each completed sequence is flushed to a partial JSONL checkpoint. Full 10,000 sequence file is not included; use original TM-OEIS data from https://github.com/B0Gec/Diofantos/blob/oeis/julia/urb-and-dasco/OEIS_easy.txt . `--raw` is only for small ablation studies; it adds full raw enumeration. `--max-nodes` on the synthesis CLI allows budgeted search (not certified if truncated). `--best-only` retains only cheapest candidates. 

## Observed results
27 tests passed. Catalog nonempty paths (raw -> representative): depth 1 9->9; 2 90->82; 3 819->681; 4 7380->5580. At depth 2, prefix 15/horizon 10: synthetic composition benchmark (48) 40 correct for 6D fallback, 6E fallback and 6E code ranking. TM-OEIS pilot (43) 10 correct for all three. Same minimum code length and distinct predicted continuations under raw and quotient search on all 91 cases. Synthetic nodes 3139 raw -> 2755 quotient; pilot 2739 ->2395. Expensive base calls were identical with shared latent caching; modest runtime improvements, measured in a fixed sequential order with shared/warm caches, not a controlled hardware benchmark. Existing 6D uses extra prefix heuristics and is not the same as raw reference. Prefix-25 rerun timed out; no new result reported for it. Full TM-OEIS unavailable. Synthetic data are tailored to earlier transform families, not generalization evidence. No claim of mathematical novelty for the known Riordan composition law; no Lean formalization yet.
