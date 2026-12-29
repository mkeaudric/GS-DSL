# GS-DSL Basic — research release (Stage 10E)

[Read the updated 54-page preprint](paper/GSDSL_Basic.pdf) · [Source, programs, and reproduction guide](GSDSL_Basic/README.md)

The Basic research release consolidates the graph-based representation, synthesis, evaluation, and verification work through Stage 10E. The earlier Stage 10D implementation and preprint remain available in the repository. This release is additive: it does not replace the existing root-level Stage 10D entry points or the benchmark dataset.

## Contents

- `paper/GSDSL_Basic.pdf`: updated paper, including the three mathematical discovery case studies in Appendix D.
- `GSDSL_Basic/GSDSL_Basic.tex`: complete modular LaTeX source with 15 monochrome diagrams.
- `GSDSL_Basic/runtime/`, `GSDSL_Basic/examples/`: original Basic runtime and executable examples.
- `GSDSL_Basic/archive/Stage10E/`: Stage 10E synthesis, selection, historical evidence, and its Stage 10D dependency.
- `GSDSL_Basic/case_studies/`: exact DSL code, search and verification scripts, and records for A059366, A052179, and A049060.
- `GSDSL_Basic/formal/` and `GSDSL_Basic/experiments/`: selected Lean formalizations and computational reproduction materials.

## Historical evaluation

The historical paired 7,008-identifier evaluation reported the following results:

| Input terms | Stage 10D Next-1 | Stage 10E Next-1 | Stage 10D Next-10 | Stage 10E Next-10 |
|---:|---:|---:|---:|---:|
| 15 | 68.55% | 71.15% | 46.36% | 50.54% |
| 25 | 70.59% | 72.40% | 52.01% | 55.18% |

Next-1 and Next-10 selections are scored separately. The historical subset is not an independent controlled comparison against TM-OEIS. The final 10,000-identifier numerical and symbolic comparison remains pending.

## Mathematical discovery studies

| OEIS identifier | Study |
|---|---|
| A059366 | Weighted triangular growth, alternating perfect-matching cycles, and a joint cycle-count refinement. |
| A052179 | Weighted walks, block Hankel determinants, and rectangular-grid spanning trees. |
| A049060 | Full-prime-support sublattices, transitive commuting permutations, and higher-dimensional counts. |

The recovered models predicted the next ten historical terms in each selected case. The proofs and mathematical extensions were subsequent assisted analysis; two models were translated manually into native executable DSL. The cases were selected from historical results and do not establish independent benchmark accuracy or global mathematical priority.

## Quick start

From the repository root, using Python 3.12:

```sh
cd GSDSL_Basic
python runtime/gsdsl_stage7c2.py --run examples/register.gs --terms 12
python check_examples.py --catalog
python experiments/crosscheck.py
python archive/Stage10E/independent.py
```

To try the archived Stage 10E demo:

```sh
cd archive/Stage10E
python demo.py
```

Consult the per-case READMEs for reproduction instructions. The historical dataset and OEIS b-files are separate inputs; the latter are not redistributed by this release. See the [Basic reproduction guide](GSDSL_Basic/README.md) for detailed instructions and LaTeX compilation.

Hyper GS-DSL is outside the validated scope of this release.
