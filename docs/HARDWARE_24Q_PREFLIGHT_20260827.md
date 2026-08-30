# IBM QPU 24Q scaling preflight — 2026-08-27

## Scope

This is the third point in scaling protocol `scaling_v1`: 6 → 12 → 24 → 48 → 80 → 109 logical qubits. It stops before hardware submission. No QPU job was submitted.

## Frozen benchmark

- Problem: `adder_block_select_n32_b8_seed0004`
- Real QUBO variables: 24
- Quadratic terms: 24
- Dummy variables: none
- Frozen benchmark digest: `4e696a2c6bb26e83519fa6d59f5634601c80f4aa4a04a9ebce58ad8be4252993`
- Mandatory validation gates A–H: pass

## Statevector resource decision

A 24Q statevector contains 16,777,216 amplitudes, or 268,435,456 bytes for the raw complex128 array. The host has 17,179,869,184 bytes of memory. Persisting a Python/JSON entry for every probability would dominate the statevector itself, so the optimizer uses the same exact statevector probabilities and QUBO expectation while omitting the exponential probability table from the artifact.

A one-iteration resource smoke performed four objective evaluations in 199.94533904199488 seconds. The fixed 30-iteration run completed in 1460.3441967499966 seconds.

## Ideal statevector result

| Field | Value |
|---|---|
| QAOA depth | 1 |
| Optimizer evaluations | 30 |
| Parameters | `[1.6255875124377057, 3.59608404785446]` |
| Simulator expectation | 17.95230516981058 |
| Optimizer converged | false; iteration budget reached |
| Full probability table persisted | false |
| Simulator result SHA-256 | `e4ed3c6fbc3533863233e8429e435fd8e0332cecf59ebb63b5ff6365329cf586` |

Artifact: `results/hardware/scaling_v1/024q/simulator/`

The parameters are the best values observed under the fixed 30-iteration budget. They are not claimed to be globally optimal.

## IBM Pittsburgh transpile-only result

| Field | 12Q | 24Q |
|---|---:|---:|
| Logical qubits | 12 | 24 |
| Transpiled depth | 45 | 45 |
| Transpiled size | 258 | 500 |
| Two-qubit gates | 36 | 72 |
| Mean readout error | 0.005299886067708333 | 0.006505330403645833 |
| Mean two-qubit gate error | 0.0013346722483097522 | 0.0020535424719292654 |

24Q calibration timestamp: `2026-08-27T18:06:21+09:00`.

Initial layout:

```text
[4, 3, 2, 23, 16, 22, 71, 72, 58, 7, 6, 5, 20, 21, 36, 59, 75, 55, 25, 24, 26, 17, 27, 28]
```

Physical layout:

```text
[4, 2, 3, 22, 16, 23, 72, 71, 58, 7, 5, 6, 20, 36, 21, 75, 59, 55, 26, 24, 25, 17, 28, 27]
```

The two-qubit count doubles with logical qubits while depth remains 45. Transpiled size grows by 1.94×. No routing explosion was observed, so the preflight gate passes.

Artifact: `results/hardware/scaling_v1/024q/preview/`

## Hardware result and pilot classification

The previously submitted job `da80v7esidac73aftslg` completed with status `DONE`. Its 4096 recovered raw counts were retained unchanged, normalized once into canonical variable order, and evaluated offline without resubmission.

| Field | Value |
|---|---:|
| Mean sampled QUBO energy | 19.44364853517138 |
| Simulator expectation | 17.95230516981058 |
| Energy gap | 1.4913433653608017 |
| Feasible probability | 0.03564453125 |
| Best feasible application cost | 0.8875 |

The result is now classified as `pilot_only: true` because 6Q, 12Q, and 24Q used different adder instances. It is excluded from the CSLA-109 sweet-spot conclusion.

## Verdict

- Real 24-variable pilot instance: pass
- Frozen pilot benchmark validation: pass
- Statevector resource smoke: pass
- Fixed-budget ideal optimization: complete, not converged
- IBM Pittsburgh hardware job: done
- Raw and canonical count totals: 4096 each
- Automatic resubmission: none
- Main sweet-spot conclusion eligibility: false

This pilot does not establish quantum advantage, circuit fidelity, physical PPA, or a CSLA-109 scaling sweet spot.
