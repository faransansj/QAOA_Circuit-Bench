# QAOA encoding and scaling research questions

The authoritative staged roadmap is `research-objectives.md`. Sizing-only benchmark v1 and `compact_v1` are `FROZEN`.

## Current anchor

Path A is background forensic recovery for the legacy 109-variable CSLA. It does not block Path B, and no core provenance artifact has been recovered.

Path B uses the approved 16-bit/4-bit-block CSLA RTL at commit `bfde98cde3b7c827c58b8fbcf6af46432284653b` and the pinned NanGate45 Liberty. Deterministic synthesis passed with 89 mapped cells. Sizing-only v1 excludes buffer insertion and dynamic power. Canonical registries fix `N_onehot=231` and `N_compact=142`, with no auxiliary variables. Full one-hot cannot fit on 156-qubit hardware; compact v1 can by capacity alone, without implying routing or depth feasibility.

## RQ-E — Encoding

> 동일한 circuit-optimization search space를 표현할 때 one-hot과 compact encoding이 QAOA optimization landscape와 hardware execution cost/quality에 얼마나 영향을 주는가?

The primary comparison holds the classical subproblem fixed: same active instances, legal options, and objective. It does not hold qubit count fixed. Stage 1 must prove legal-state decoding, objective and optimum parity, invalid-state semantics, and characterize coefficients, interactions, ideal-QAOA quality, feasibility, hit probabilities, transpiled depth, and two-qubit gates.

No exact Small/Medium/Large sizes are selected yet. Compact encoding cannot enter main scaling until classical equivalence passes and compact encoding v1 is frozen.

## RQ-S — Main compact scaling

> 동일한 frozen CSLA benchmark와 frozen compact encoding에서 QAOA active problem scale을 증가시킬 때, 더 넓은 설계공간 탐색의 이득과 실제 QPU degradation 사이에 merged full-circuit optimization utility를 최대화하는 empirical sweet spot이 존재하는가?

After benchmark and encoding freeze, the default grid is `6, 12, 24, 32, 36, 48, 80, N_compact`. Remove values above frozen `N_compact`; retain 32/36 as the classical full-state simulation transition region. Encoding is immutable throughout Stage 2.

The primary metric is:

```text
full_objective_improvement
= reference_full_objective - merged_candidate_full_objective
```

Restricted-subproblem energy is diagnostic, not primary.

## Stage 3 — Encoding cross-check

After Stage 2 identifies `n*`, compare compact and one-hot encodings on the same underlying subproblem within hardware capacity. Different qubit counts are valid. A same-qubit-budget comparison is optional exploratory analysis and must be separated because its underlying problem sizes differ.

## Experimental separation

- Stage 1: encoding development and calibration, no main-scaling claim.
- Freeze gate: benchmark and compact encoding v1 must both freeze.
- Stage 2: one frozen compact encoding, main sweet-spot experiment.
- Stage 3: secondary encoding cross-check after Stage 2.
- `pilot_scaling_v1`: archived pipeline validation only; excluded from RQ-S.

No QPU result may trigger changes to benchmark, objective, active sets, or encoding. Neither encoding may be pruned merely to fit hardware capacity.
