# Benchmark Specification

## Scope

Version 0.1.0 defines unsigned combinational adders partitioned into fixed blocks. For each block `b`, the legal architecture set is RCA, CLA, or CSLA. The application variable is

```text
x[b,a] = 1 iff block b uses architecture a.
```

Exactly one architecture is legal per block. An application assignment is therefore an element of `{rca, cla, csla}^B`, with `3^B` feasible designs. QUBO bitstrings outside that set are encoding artifacts, not valid circuits.

## What QAOA optimizes

QAOA optimizes the Ising image of a named QUBO formulation. Evaluation decodes probabilities back to application assignments and reports feasibility, proxy area, proxy delay, objective cost, optimal probability, and regret. QUBO energy alone is not a circuit metric.

## Objective

For baseline RCA area `A0` and delay `D0`, the balanced objective is

```text
f(x) = lambda_area A(x)/A0 + lambda_delay D(x)/D0.
```

`area_only`, `delay_only`, and `balanced_area_delay` profiles are stored for every instance. `qubo_v1` uses the configured balanced profile. Delay may include adjacent-block transition coefficients.

## Axes

The generated v0.1 axes are bit widths 4, 8, 16, and 32; block count; QUBO variables; quadratic term count and density; QAOA depth; and shot budget. Exact statevector acceptance is restricted to the smallest smoke instance.

## Versioning and freeze

Drafts live under `benchmarks/draft/`. A benchmark can be copied to `benchmarks/vMAJOR.MINOR.PATCH` only after gates A-H pass. Frozen files are checksum-protected and never edited. Any problem, coefficient, split, or schema change requires a new semantic version.
