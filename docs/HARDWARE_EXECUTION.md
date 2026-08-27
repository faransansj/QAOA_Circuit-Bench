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

Unavailable backend calibration or QPU timing fields remain null. A completed run also records the ideal simulator expectation and `energy_gap = mean_sampled_qubo_energy - simulator_expectation`. A smoke run demonstrates pipeline connectivity only; it is not evidence of quantum advantage or measured physical PPA.

## 12Q scaling point

The fixed scale sequence is 6 → 12 → 24 → 48 → 80 → 109 logical qubits. The implemented 12Q point uses the real `adder_block_select_n8_b4_seed0002` formulation and stores all stages below `results/hardware/scaling_v1/012q/`.

```bash
uv run qcb run-qaoa \
  --benchmark benchmarks/v0.1.0 \
  --protocol configs/qaoa_12q_p1.yaml \
  --problem-id adder_block_select_n8_b4_seed0002 \
  --output results/hardware/scaling_v1/012q/simulator

uv run qcb run-qpu \
  --benchmark benchmarks/v0.1.0 \
  --result results/hardware/scaling_v1/012q/simulator/qaoa_result.json \
  --backend ibm_pittsburgh \
  --shots 4096 \
  --optimization-level 1 \
  --transpiler-seed 0 \
  --output results/hardware/scaling_v1/012q/preview \
  --transpile-only
```

After review and explicit approval, use a separate output directory and add `--confirm-hardware` instead of `--transpile-only`.

## 24Q scaling point

The 24Q point uses `adder_block_select_n32_b8_seed0004`. Its exact statevector optimizer omits only the exponential final probability table; it retains the fixed-depth circuit, expectation, optimizer budget, and parameters.

```bash
uv run qcb run-qaoa \
  --benchmark benchmarks/v0.1.0 \
  --protocol configs/qaoa_24q_p1.yaml \
  --problem-id adder_block_select_n32_b8_seed0004 \
  --output results/hardware/scaling_v1/024q/simulator

uv run qcb run-qpu \
  --benchmark benchmarks/v0.1.0 \
  --result results/hardware/scaling_v1/024q/simulator/qaoa_result.json \
  --backend ibm_pittsburgh \
  --shots 4096 \
  --optimization-level 1 \
  --transpiler-seed 0 \
  --output results/hardware/scaling_v1/024q/preview \
  --transpile-only
```

The recorded 24Q preflight has depth 45 and 72 two-qubit gates. Hardware output remains `results/hardware/scaling_v1/024q/run_001/` and requires separate approval.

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
