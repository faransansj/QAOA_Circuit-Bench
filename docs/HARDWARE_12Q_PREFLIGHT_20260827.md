# IBM QPU 12Q scaling preflight — 2026-08-27

## Scope

Scaling protocol `scaling_v1` is fixed at 6 → 12 → 24 → 48 → 80 → 109 logical qubits. This implementation stops at 12Q. It reuses the frozen application → QUBO → Ising pipeline and adds no dummy variables. No QPU job was submitted.

## Frozen benchmark

- Problem: `adder_block_select_n8_b4_seed0002`
- Real QUBO variables: 12
- Quadratic terms: 12
- Frozen benchmark digest: `4e696a2c6bb26e83519fa6d59f5634601c80f4aa4a04a9ebce58ad8be4252993`
- Mandatory validation gates A–H: pass
- Existing 6Q benchmark and results: unchanged

## Ideal statevector source

| Field | Value |
|---|---|
| QAOA depth | 1 |
| Parameters | `[0.8677958942134512, 3.4666811173277745]` |
| Simulator expectation | 10.597754851926817 |
| Probability mass | 0.9999999999999998 |
| Feasible probability | 0.21814779408947524 |
| Best feasible application cost | 0.975 |
| Simulator result SHA-256 | `32252b396fffbfdcae67ba3e0445a95632a7601698220707f7df918214557ecf` |

Artifact: `results/hardware/scaling_v1/012q/simulator/`

## IBM Pittsburgh transpile-only result

| Field | Value |
|---|---|
| Backend | `ibm_pittsburgh` |
| Calibration timestamp | `2026-08-27T16:54:28+09:00` |
| Logical qubits | 12 |
| Physical layout | `[4, 2, 3, 24, 16, 23, 77, 64, 65, 75, 59, 55]` |
| Initial layout | `[3, 2, 4, 23, 16, 24, 65, 64, 77, 59, 75, 55]` |
| Transpiled depth | 45 |
| Transpiled size | 258 |
| Two-qubit gates | 36 CZ |
| Mean readout error | 0.005299886067708333 |
| Mean two-qubit gate error | 0.0013346722483097522 |
| Shots requested | 4096 |

Artifact: `results/hardware/scaling_v1/012q/preview/`

The 6Q smoke used depth 43 and 18 two-qubit gates. At 12Q, the two-qubit count grows by 2× while depth grows from 43 to 45. This is not a routing explosion, so the preflight gate passes. Calibration values are a point-in-time backend record, not measured circuit fidelity.

## Artifact contract

```text
results/hardware/scaling_v1/
└── 012q/
    ├── simulator/
    ├── preview/
    └── run_001/       # created only after explicit hardware approval
```

The parent protocol defines generic zero-padded scale and run directory formats for future points. A completed hardware run records raw and canonical counts, all required transpilation metadata, simulator expectation, and `energy_gap = mean_sampled_qubo_energy - simulator_expectation`.

## Hardware result

The separately approved 4096-shot run completed as IBM Runtime job `da7vktm0ukec7383qdjg`.

| Field | Value |
|---|---:|
| Mean sampled QUBO energy | 11.841140750249025 |
| Simulator expectation | 10.597754851926817 |
| Energy gap | 1.2433858983222077 |
| Best sampled QUBO energy | 0.9750000000000014 |
| Feasible probability | 0.1689453125 |
| Best feasible application cost | 0.975 |

Raw and canonical counts are preserved in `results/hardware/scaling_v1/012q/run_001/counts.json`. The run recorded `git_dirty=true`; this is provenance, not a claim that the QPU result is invalid.

## Verdict

- Real 12-variable optimization instance: pass
- Frozen benchmark validation and checksums: pass
- Ideal statevector parameter optimization: pass
- IBM Pittsburgh transpile-only: pass
- Abnormal transpilation growth: not observed
- Approved QPU run: complete
- Next gate: 24Q statevector resource preflight

This experiment does not establish quantum advantage, circuit fidelity, or physical PPA.
