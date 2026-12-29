# GS-DSL

### A Graph-Based Domain-Specific Language for Integer Sequence Synthesis and Verification

![Status](https://img.shields.io/badge/status-active_research-blue)
![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Lean](https://img.shields.io/badge/formalization-Lean_4-purple)
![Research](https://img.shields.io/badge/research-experimental_mathematics-orange)
![Stage](https://img.shields.io/badge/verified_stage-10D-green)

**GS-DSL** is a graph-based domain-specific language and experimental program synthesis framework for discovering, representing, predicting, and formally reasoning about integer sequences.

Rather than treating sequence discovery exclusively as numerical prediction or symbolic regression, GS-DSL represents mathematical structures as executable generative programs using graph productions, integer registers, weighted transitions, delayed emissions, conditional rules, and observation functions.

The project explores a fundamental research question:

> Can diverse mathematical sequences be discovered, represented, and verified within a unified graph-based generative language?

GS-DSL lies at the intersection of experimental mathematics, symbolic artificial intelligence, automated mathematical discovery, enumerative combinatorics, program synthesis, and formal verification.

## Table of Contents

- Overview
- Motivation
- Language Design
- Syntax and Examples
- System Architecture
- Mathematical Foundations
- Formal Verification
- Experimental Results
- Getting Started
- Research Roadmap
- Limitations
- Contributing
- Citation

## 1. Overview

Given a finite integer sequence prefix, such as:

```text
0, 1, 1, 2, 3, 5, 8, 13
```

GS-DSL attempts to discover an executable mathematical representation capable of reproducing the observed terms and generating subsequent terms.

Unlike conventional sequence prediction systems, GS-DSL aims to produce interpretable generative programs rather than numerical predictions alone.

The framework investigates several complementary capabilities:

- Integer sequence discovery and extrapolation.
- Symbolic program synthesis.
- Linear and nonlinear recurrence representation.
- Generating-function-based discovery.
- Generating trees and succession rules.
- Weighted graph productions.
- Register-based mathematical computation.
- Sequence transformations.
- Candidate generation, selection, and ranking.
- Formal verification of selected semantic and synthesis properties.

## 2. Motivation

Integer sequences can arise from fundamentally different mathematical structures.

A sequence may originate from a recurrence relation, generating function, combinatorial construction, arithmetic function, graph enumeration, digit transformation, or another algorithmic process.

These representations are often studied using separate mathematical tools.

GS-DSL investigates whether a common graph-based language can provide a unified representation for multiple classes of sequence-generating mechanisms.

Its objective is not merely to predict the next number, but to discover an executable mathematical structure explaining how a sequence is generated.

## 3. Language Design

A GS-DSL program describes a population of labeled tokens evolving across discrete levels.

Each token may contain integer-valued registers and generate new tokens according to production rules.

The core language consists of the following primitives:

| Primitive | Description |
|---|---|
| `state` | Declares a state and its integer registers. |
| `start` | Defines the initial token population. |
| `at` | Specifies the source state of a production rule. |
| `emit` | Generates a destination token. |
| `weight` | Specifies the multiplicity of an emission. |
| `after` | Specifies the emission delay. |
| `when` | Defines a conditional guard. |
| `for` | Generates parameterized productions over a range. |
| `observe` | Defines how tokens contribute to sequence outputs. |
| `view` | Specifies a transformed view of a program. |
| `transform` | Applies a supported sequence transformation. |

The language combines concepts from weighted automata, generating trees, register machines, succession rules, and discrete dynamical systems.

## 4. Syntax and Examples

### 4.1 Fibonacci Sequence

```text
state F(x,y)
start 1 as F(0,1)
at F: emit F(y,x+y) weight 1 after 1 when 1
observe F: x
```

Output:

```text
0, 1, 1, 2, 3, 5, 8, 13, 21, 34, ...
```

The program represents the Fibonacci sequence through a register transition:

```text
(x, y) → (y, x + y)
```

### 4.2 Powers of Two

```text
state A()
start 1 as A()
at A: emit A() weight 2 after 1 when 1
observe A: 1
```

Output:

```text
1, 2, 4, 8, 16, 32, 64, ...
```

Each token produces two descendants at the next level.

### 4.3 Factorial Sequence

```text
state F(n,x)
start 1 as F(0,1)
at F: emit F(n+1,x*(n+1)) weight 1 after 1 when 1
observe F: x
```

Output:

```text
1, 1, 2, 6, 24, 120, 720, 5040, ...
```

This example illustrates register-based nonlinear computation.

### 4.4 Square Numbers

```text
state S(n)
start 1 as S(0)
at S: emit S(n+1) weight 1 after 1 when 1
observe S: n*n
```

Output:

```text
0, 1, 4, 9, 16, 25, 36, 49, ...
```

The observation function converts the evolving register value into the desired sequence.

### 4.5 Weighted Graph Representation

The Fibonacci sequence can also be represented through a weighted population graph.

```text
state A()
state B()
start 1 as A()
at A: emit A() weight 1 after 1 when 1
at A: emit B() weight 1 after 1 when 1
at B: emit A() weight 1 after 1 when 1
observe B: 1
```

```mermaid
flowchart LR
    A((A))
    B((B))
    A -->|1| A
    A -->|1| B
    B -->|1| A
```

Output:

```text
0, 1, 1, 2, 3, 5, 8, 13, ...
```

Different GS-DSL programs may generate the same integer sequence. Discovering and certifying equivalences between such representations is an important research direction.

## 5. System Architecture

```mermaid
flowchart TD
    A[Integer Sequence Prefix] --> B[Sequence Analysis]
    B --> C[Candidate Generation]

    C --> D1[Recurrence Discovery]
    C --> D2[Generating Functions]
    C --> D3[Generating Trees]
    C --> D4[Graph Productions]
    C --> D5[Arithmetic and Digit Patterns]
    C --> D6[Sequence Transformations]

    D1 --> E[Candidate Program Pool]
    D2 --> E
    D3 --> E
    D4 --> E
    D5 --> E
    D6 --> E

    E --> F[Prefix Validation]
    F --> G[Candidate Selection and Ranking]
    G --> H[Prediction and Program Output]

    H --> I[Executable GS-DSL Program]
    H --> J[Numerical Forecast]
    I --> K[Semantic Verification]
    K --> L[Certificate for Supported Fragments]
```

The architecture separates candidate discovery, execution, ranking, prediction, and verification.

A candidate that reproduces an observed prefix is not necessarily the correct mathematical explanation of the sequence. Consequently, GS-DSL treats candidate selection as a distinct research problem.

## 6. Mathematical Foundations

GS-DSL draws upon several areas of mathematics and theoretical computer science.

| Area | Role in GS-DSL |
|---|---|
| Graph Theory | State transitions and production graphs. |
| Enumerative Combinatorics | Generating trees and succession rules. |
| Linear Algebra | Weighted transition matrices and equivalence certificates. |
| Generating Functions | Representation and discovery of sequence structures. |
| Number Theory | Arithmetic, multiplicative, and digit-based sequence families. |
| Automata Theory | Weighted state-transition semantics. |
| Symbolic Computation | Recurrence and mathematical expression discovery. |
| Program Synthesis | Construction of executable candidate programs. |
| Formal Methods | Semantic correctness and mathematical certification. |
| Experimental Mathematics | Computational exploration and conjecture generation. |

### Linear Graph Fragment

For a constant, unit-delay weighted graph, population evolution can be expressed as:

$$
\mathbf{v}_{n+1}=M\mathbf{v}_n
$$

The sequence output is defined by an observation vector:

$$
a_n=\mathbf{c}^{\mathsf T}\mathbf{v}_n
$$

Consequently,

$$
a_n=\mathbf{c}^{\mathsf T}M^n\mathbf{v}_0.
$$

The corresponding ordinary generating function is:

$$
A(z)=\mathbf{c}^{\mathsf T}(I-zM)^{-1}\mathbf{v}_0.
$$

This establishes a connection between the linear fragment of GS-DSL, rational generating functions, linear recurrence sequences, and weighted automata.

The broader language extends this representation through registers, conditional productions, parameterized rules, and delayed emissions.

## 7. Formal Verification

Selected GS-DSL semantics and mathematical properties are formalized in Lean 4.

The formalization distinguishes three fundamentally different guarantees.

### Execution Correctness

The executable evaluator agrees with the specified mathematical semantics for supported language fragments.

### Template-Relative Synthesis Guarantees

Within a finite hypothesis template, a future sequence block is forced when every candidate consistent with the observed prefix generates the same block.

If surviving candidates disagree, the synthesis procedure may abstain.

### Program Equivalence

For supported linear graph programs, integer matrix identities can certify equivalence to a proposed linear recurrence at every index.

These guarantees must not be confused with universal prediction correctness.

A program can be mathematically verified to implement a recurrence while still predicting the wrong continuation of an observed sequence.

### Formal Reproduction Results

| Verification experiment | Cases |
|---|---:|
| Lean–Python program trace agreement | 210 |
| Lean–Python synthesis query agreement | 307 |

Formal verification of the entire hybrid discovery and prediction pipeline is not currently claimed.

## 8. Experimental Results

GS-DSL has been experimentally evaluated using integer sequences from an OEIS Easy snapshot associated with the TM-OEIS benchmark.

### Stage 10D — Hybrid Prediction

The following results were obtained on a historical evaluation subset containing 7,008 sequence identifiers.

| Input terms | Next-1 accuracy | Next-10 accuracy |
|---:|---:|---:|
| 15 | 68.55% | 46.36% |
| 25 | 70.59% | 52.01% |

**Next-1:** Exact prediction of the next integer.

**Next-10:** Exact prediction of all ten subsequent integers.

Missing forecasts are counted as failures.

The scalar and ten-term forecasts are produced through separate selection procedures and need not correspond to the same generative program.

### Linear Candidate Evaluation

On the 10,000-sequence OEIS Easy snapshot, 2,810 of 2,997 linear candidates inferred from 25 input terms correctly predicted the next ten terms.

However, 132 of those successful candidates subsequently failed at a later index.

This demonstrates the distinction between short-horizon predictive accuracy and identification of the underlying mathematical sequence.

### Benchmark Qualification

These results are preliminary research findings.

The historical evaluation subset includes development exposure, and the reported results do not constitute an independent, controlled head-to-head comparison against published TM-OEIS models.

Further work is required to establish generalization, benchmark independence, symbolic discovery accuracy, and computational efficiency.

## 9. Getting Started

### Requirements

- Python 3.12 or 3.13
- Python dependencies specified by the corresponding release
- Lean 4, optionally, for formal verification
- OEIS Easy dataset, for benchmark reproduction

The historical CPU-based benchmark does not require a GPU.

### Clone the Repository

```bash
git clone https://github.com/mkeaudric/GS-DSL.git
cd GS-DSL
```

### Create a Virtual Environment

Linux, macOS, or WSL:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### Benchmark Reproduction

For the historical Stage 9F benchmark package, place `OEIS_easy.txt` in the benchmark working directory.

Run a small pilot experiment:

```bash
python benchmark_full.py OEIS_easy.txt --limit 100 --workers 2 --timeout 60 --output pilot100
```

Run the complete historical benchmark:

```bash
python benchmark_full.py OEIS_easy.txt --workers 2 --timeout 60 --output run10000
```

The full benchmark evaluates 10,000 sequence identifiers using both 15-term and 25-term prefixes, resulting in 20,000 prediction queries.

Benchmark entry points and dependencies may differ between research stages. Consult the instructions accompanying the corresponding release.

## 10. Research Roadmap

GS-DSL is an ongoing research project.

### Language and Mathematical Representation

- [x] Core graph-based language
- [x] Weighted productions
- [x] Integer registers
- [x] Conditional production rules
- [x] Delayed emissions
- [x] Parameterized generating trees
- [x] Sequence transformations
- [ ] Extended compositional language semantics
- [ ] Generalized graph induction

### Automated Discovery

- [x] Linear recurrence discovery
- [x] Generating-function-based candidate generation
- [x] Generating-tree candidate search
- [x] Arithmetic and digit-based candidate families
- [x] Hybrid candidate selection
- [x] Multi-horizon prediction
- [ ] Improved candidate ranking
- [ ] Unified symbolic and numerical output selection
- [ ] General-purpose symbolic program synthesis

### Formal Verification

- [x] Selected execution semantics in Lean 4
- [x] Finite-template synthesis guarantees
- [x] Linear recurrence equivalence certificates
- [x] Lean–Python reproduction experiments
- [ ] Extended formalization of nonlinear fragments
- [ ] Verification of additional synthesis modules
- [ ] End-to-end certified discovery pipeline

### Experimental Evaluation

- [x] Historical 10,000-sequence benchmark
- [x] Multi-horizon accuracy evaluation
- [x] Candidate-family sensitivity analysis
- [ ] Independent held-out benchmark
- [ ] Controlled comparison with existing sequence discovery systems
- [ ] Comprehensive ablation studies
- [ ] Runtime and memory optimization
- [ ] Symbolic complexity evaluation

### Future Research — Hyper GS-DSL

Hyper GS-DSL is a proposed extension of the current language.

Potential research directions include compositional generative systems, higher-order production rules, interactions between multiple GS-DSL programs, and richer mathematical abstractions.

Hyper GS-DSL is not part of the current validated implementation.

## 11. Limitations

Integer sequence discovery is fundamentally underdetermined.

Infinitely many mathematical functions and generative programs can reproduce the same finite sequence prefix while generating different continuations.

GS-DSL does not claim to solve this general identification problem.

Its practical performance depends on the expressiveness of the candidate language, available hypothesis classes, search budgets, candidate ranking strategies, and benchmark composition.

Current formal guarantees apply only to explicitly specified semantic fragments and finite synthesis templates.

The project is experimental and should not be treated as a production-ready mathematical reasoning system.

## 12. Related Research

GS-DSL is connected to research in:

- The On-Line Encyclopedia of Integer Sequences (OEIS).
- Automated integer sequence discovery.
- TM-OEIS and transformer-based sequence prediction.
- Symbolic regression.
- Syntax-guided program synthesis.
- Weighted automata.
- Generating trees and succession rules.
- Automated theorem proving.
- Computer-assisted mathematical discovery.

Relevant resources:

- [OEIS](https://oeis.org/)
- [Lean 4](https://lean-lang.org/)
- [Mathlib](https://github.com/leanprover-community/mathlib4)
- [Syntax-Guided Synthesis](https://sygus.org/)

## 13. Contributing

Contributions and research discussions are welcome, particularly in the following areas:

- Mathematical representation and language expressiveness.
- Sequence discovery algorithms.
- Symbolic program synthesis.
- Graph-based generative models.
- Formal verification in Lean 4.
- Benchmark methodology and reproducibility.
- Candidate search and ranking optimization.
- Counterexamples and failure analysis.

Bug reports, mathematical counterexamples, independent benchmark results, and alternative generative representations are especially valuable.

## 14. Citation

If you use GS-DSL in academic or experimental research, please cite the accompanying preprint.

```bibtex
@unpublished{audric2026gsdsl,
  author = {Audric, Michael},
  title  = {GS-DSL: A Graph-Based Domain-Specific Language
            for Integer Sequence Synthesis and Verification},
  year   = {2026},
  note   = {Research preprint}
}
```

## 15. Author

**Michael Audric**

Research interests: experimental mathematics, graph theory, combinatorics, symbolic computation, program synthesis, and automated mathematical discovery.

GitHub: [@mkeaudric](https://github.com/mkeaudric)

---

GS-DSL is an ongoing investigation into the relationship between mathematical structures, executable generative languages, automated discovery, and formal verification.

**From integer sequences to executable mathematical structures.**