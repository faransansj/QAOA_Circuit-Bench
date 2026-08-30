# Research objectives and staged roadmap

Status: research anchor fixed; sizing-only benchmark v1 and `compact_v1` are `FROZEN`; Stage 1 is next.

## Evidence anchor

Path A retains legacy 109-variable CSLA forensic recovery as a non-blocking background task. No provenance-backed original Q matrix, generator/config, mapped netlist/mapping, buffer mapping, or reference assignment/constraints has been found.

Path B is the main path. The approved source is `mostafa-elgendy22/Adder-Subtractor-Circuits` commit `bfde98cde3b7c827c58b8fbcf6af46432284653b`, `DATA_WIDTH=16`, `BLOCK_SIZE=4`. The pinned NanGate45 Liberty binding and deterministic synthesis pass produced 89 mapped cells. Natural one-hot sizing uses 231 binary variables; the unfrozen buffer analysis gives a natural one-hot range of 231–320. Full one-hot QAOA therefore cannot fit within 156 qubits without changing the search space.

Benchmark v1 excludes buffer insertion and dynamic power. Canonical registries now fix `N_onehot=231` and `N_compact=142`, with no auxiliary variables. Buffer insertion is a separately versioned v2 extension.

## Stage 1 — Encoding Development & Calibration

RQ-E: When one circuit-optimization search space is represented by one-hot and compact encodings, how do the encodings change the QAOA optimization landscape and hardware execution cost/quality?

The primary unit is the same underlying optimization subproblem: identical active instances, legal sizing options, and objective. Qubit counts may differ. Small/Medium/Large labels remain unset until objective, buffer rule, benchmark, and selection inputs exist.

Required checks are legal-assignment bijection/decoding, classical objective energy parity, exact-optimum parity, invalid compact-state handling, coefficient range, interaction/edge count, ideal-QAOA expectation, feasible probability, optimum/near-optimum hit probability, transpiled depth, and two-qubit gate count. Compact encoding cannot enter main scaling until it preserves the classical problem and compact encoding v1 is frozen.

## Stage 2 — Main Compact QPU Scaling

RQ-S: For one frozen CSLA benchmark and one frozen compact encoding, does increasing QAOA active-problem scale reveal an empirical sweet spot between broader design-space exploration and real-QPU degradation, measured by full-circuit optimization utility?

The default grid is `6, 12, 24, 32, 36, 48, 80, N_compact`. Remove points above frozen `N_compact`. Keep 32/36 around the classical full-state simulation transition. The primary metric is improvement of the merged full assignment under the unchanged full-circuit objective, not restricted-subproblem energy.

Encoding, objective, and active sets cannot change after results are observed.

## Stage 3 — Encoding Cross-check

After Stage 2 identifies sweet spot `n*`, compare compact and one-hot representations of the same underlying classical subproblem within hardware capacity. Different qubit counts are expected and allowed. This problem-matched comparison is primary.

A same-hardware-qubit-budget comparison may be exploratory only. It changes underlying problem size and must be reported separately.

## Fixed principles

1. Main scaling uses one frozen encoding.
2. Encoding comparison is primarily problem-matched, not qubit-matched.
3. QPU results cannot change active sets, encoding, objective, or benchmark definition.
4. One-hot options are not removed to fit 156 qubits.
5. Compact search space is not reduced to fit 156 qubits.
6. Final `N_compact` follows naturally after buffer-rule and encoding freeze.
7. Stage 1 precedes benchmark/encoding freeze and Stage 2.
8. Stage 3 is secondary and begins only after Stage 2 results.
9. `pilot_scaling_v1` remains pipeline evidence only because 6Q/12Q/24Q used different problem instances.
