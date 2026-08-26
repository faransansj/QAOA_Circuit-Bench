# IBM QPU hardware smoke — 2026-08-26

## Scope

This run verifies the pipeline from a frozen benchmark through IBM QPU sampling and decoded application-level evaluation. It does not test quantum advantage and does not report physical PPA.

## Provenance

| Field | Value |
|---|---|
| Benchmark | `benchmarks/v0.1.0` |
| Benchmark digest | `4e696a2c6bb26e83519fa6d59f5634601c80f4aa4a04a9ebce58ad8be4252993` |
| Problem | `adder_block_select_n4_b2_seed0001` |
| Formulation | `qubo_v1` |
| Simulator source | `results/simulator/qpu-source-20260826T035950Z/qaoa_result.json` |
| Simulator result SHA-256 | `ad450da2d1e9b2bf1d064933c16d60cfddd859fe6664ca67102b40569deaaca9` |
| Transpile-only preview | `results/hardware/qpu-preview-20260826T035950Z/transpilation.json` |
| Hardware result | `results/hardware/qpu-smoke-20260826T035950Z/run.json` |
| IBM Runtime job | `da76cke0ukec7382sl40` |
| Backend | `ibm_pittsburgh` |
| Engine | `ibm-runtime-sampler` |
| Qiskit | `2.5.2` |
| qiskit-ibm-runtime | `0.49.0` |
| Recorded Git commit | `3a68ff705d82e80dea675668373761b26b2103c0` |
| Recorded Git state | dirty |

The dirty Git state is retained in the artifact. The hardware adapter implementation had not yet been committed when this run was submitted.

## Fixed-parameter protocol

- QAOA depth: `p=1`
- Parameters: `gamma_0=-1.0093323978847741`, `beta_0=0.3722837824379105`
- Parameter source: ideal statevector optimization
- Hardware optimization: none
- Shots: `4096`
- Transpiler optimization level: `1`
- Transpiler seed: `0`

## Transpilation

| Metric | Value |
|---|---:|
| Logical qubits | 6 |
| Backend qubits | 156 |
| Initial layout | `[59, 55, 54, 141, 142, 143]` |
| Physical qubits | `[59, 54, 55, 141, 143, 142]` |
| Depth | 43 |
| Size | 124 |
| CZ gates | 18 |
| Two-qubit gates | 18 |
| RZ gates | 56 |
| SX gates | 44 |
| Measurements | 6 |

Backend metadata recorded at `2026-08-26T12:45:07+09:00` reported a mean readout error of `0.0023600260416666665` and a mean two-qubit gate error of `0.001109195009181909`. These are summaries of available backend metadata, not measurements produced by this experiment.

## Results

| Metric | Ideal statevector | IBM QPU |
|---|---:|---:|
| Mean QUBO energy | 6.141085781598257 | 6.251596070962402 |
| Best feasible application cost | 0.975 | 0.975 |
| Feasible probability | 0.38212285493108816 | 0.3759765625 |

The hardware mean-energy difference from the ideal result was `+0.11051028936414564`. The QPU returned `1540` feasible shots out of `4096`. The best feasible bitstring was `010010`, decoded as `("cla", "cla")`, with application cost `0.975`, raw area proxy `4.8`, and raw delay proxy `3.0`.

Raw and canonical counts each sum to `4096`. The artifact contains 61 distinct sampled states. Raw Qiskit counts are preserved without repair in `counts.json` and `run.json`.

The recorded wall-clock duration was `11.068702541990206` seconds. IBM Runtime did not provide QPU execution seconds, so `qpu_execution_seconds` remains `null`; wall-clock duration must not be interpreted as physical QPU execution time.

## Integrity

- `HardwareQaoaRunResult` schema validation passed.
- Frozen benchmark checksums and benchmark digest validation passed before submission.
- Simulator result, QUBO, and Ising identity checks passed before backend access.
- Raw counts and canonical normalized counts match their dedicated artifact.
- Credential scan found no token in result artifacts.
- Per-directory SHA-256 manifests are stored beside the simulator, preview, and hardware artifacts.

## Interpretation boundary

This successful smoke run demonstrates end-to-end connectivity and artifact integrity. It does not establish quantum advantage, statistical reproducibility, superiority over classical methods, or measured physical PPA. Additional QPU runs require a separately approved repetition protocol.
