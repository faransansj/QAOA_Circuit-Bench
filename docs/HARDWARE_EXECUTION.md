# IBM QPU hardware execution

The hardware path samples fixed parameters. It never optimizes QAOA parameters on a QPU.

```text
frozen benchmark + verified simulator result
  -> canonical QUBO/Ising identity checks
  -> gamma_0, beta_0, gamma_1, beta_1, ... binding
  -> backend transpilation
  -> optional transpile-only review
  -> explicit --confirm-hardware
  -> IBM Runtime SamplerV2
  -> lossless raw counts + canonical counts
  -> QUBO and application-level evaluation
```

## Bit ordering

Canonical bitstrings are `x[0] x[1] ... x[n-1]`; variable 0 is leftmost. QAOA logical qubit `q[i]` represents Ising/QUBO variable `i`. Measurement maps `q[i]` to classical bit `c[i]`. Qiskit displays a count key as `c[n-1] ... c[0]`, so hardware keys are reversed exactly once before QUBO evaluation. Transpiler layout changes physical placement, not this classical-to-logical mapping.

`normalize_qiskit_counts_bitstring()` rejects non-binary, wrong-width, or multi-register keys. Raw keys remain unchanged in `counts.json` and `run.json`. No infeasible bitstring is repaired.

## Preflight and submission

First generate simulator parameters from the same frozen benchmark. Older simulator artifacts without QUBO and Ising hashes are intentionally rejected.

```bash
uv run qcb run-qaoa \
  --benchmark benchmarks/v0.1.0 \
  --protocol configs/qaoa_ideal_smoke.yaml \
  --output results/simulator/qpu-source

uv run qcb run-qpu \
  --benchmark benchmarks/v0.1.0 \
  --result results/simulator/qpu-source/qaoa_result.json \
  --backend <IBM_BACKEND_NAME> \
  --shots 4096 \
  --optimization-level 1 \
  --output results/hardware/eagle-smoke-preview \
  --transpile-only
```

Review the benchmark digest, backend, initial/final physical layout, depth, gate counts, two-qubit gate count, calibration fields when available, account, queue, and expected cost. Then use a new empty output directory and explicitly confirm paid hardware submission:

```bash
uv run qcb run-qpu \
  --benchmark benchmarks/v0.1.0 \
  --result results/simulator/qpu-source/qaoa_result.json \
  --backend <IBM_BACKEND_NAME> \
  --shots 4096 \
  --optimization-level 1 \
  --output results/hardware/eagle-smoke \
  --confirm-hardware
```

The command verifies frozen checksums, the canonical benchmark digest, QUBO/Ising IDs and hashes, simulator provenance, and parameter length before constructing an IBM Runtime service. `--transpile-only` never creates a Sampler job.

## Result files

```text
results/hardware/<run>/
├── run.json             # canonical HardwareQaoaRunResult
├── counts.json          # raw Qiskit and normalized canonical counts
├── transpilation.json   # source binding and transpilation metadata
└── evaluation.json      # sampled QUBO and feasible application metrics
```

Unavailable backend calibration or QPU timing fields remain null. A smoke run demonstrates pipeline connectivity only; it is not evidence of quantum advantage or measured physical PPA.

## Repeat summaries

Use `protocols/hardware/repeat_v0.1.yaml` before spending additional QPU time. After each separately approved run, aggregate only runs with identical benchmark, simulator source, backend, parameters, shots, and transpiler settings:

```bash
uv run qcb summarize-qpu-repeats \
  --run results/hardware/<run-1> \
  --run results/hardware/<run-2> \
  --run results/hardware/<run-3> \
  --output results/hardware/qpu-repeat-summary
```

The command rejects protocol drift and duplicate job IDs, then writes `summary.json`, `report.md`, and `checksums.sha256`. A single-run summary is valid but reports sample standard deviation as unavailable.
