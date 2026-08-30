# qaoa-circuit-opt

`qaoa-circuit-opt` is a reproducible infrastructure benchmark for optimizing classical unsigned-adder block architectures with QUBO, Ising Hamiltonians, exact classical methods, heuristics, and QAOA. The Python package is `qaoa_circuit_bench`; the CLI is `qcb`.

The research question is not whether an arbitrary Verilog design can be converted to QUBO. It is whether QAOA quality and execution cost can be measured consistently as a validated application-level circuit design space is encoded into increasingly difficult formulations.

## Architecture

```text
Application Problem (adder + legal block choices)
  -> Optimization Formulation
  -> canonical QUBO artifact
  -> canonical Ising artifact
  -> exact / heuristic / QAOA execution
  -> decoded application-level evaluation
```

Application problems may have multiple formulations. Qiskit objects are never benchmark storage formats. Benchmark definitions and exact references live under `benchmarks/`; experiment outputs live only under `results/`.

## Install

Python 3.12 is required because the locked Qiskit stack is tested here on 3.12; Python 3.13+ is not part of the v0.1 acceptance matrix.

```bash
uv sync --all-extras
uv run qcb doctor
```

Yosys, ABC, Aer, IBM Runtime, and IBM credentials are optional capabilities. Missing tools are reported as `unavailable`, never replaced with fabricated data.

## Five-minute quick start

```bash
uv run qcb generate \
  --config configs/benchmark_v0.1.yaml \
  --output benchmarks/draft/v0.1.0
uv run qcb validate benchmarks/draft/v0.1.0
uv run qcb solve-reference benchmarks/draft/v0.1.0 --solver exact-design-space
uv run qcb run-qaoa \
  --benchmark benchmarks/draft/v0.1.0 \
  --protocol configs/qaoa_ideal_smoke.yaml \
  --output results/simulator/smoke
uv run qcb evaluate \
  --benchmark benchmarks/draft/v0.1.0 \
  --results results/simulator/smoke
uv run qcb freeze benchmarks/draft/v0.1.0 \
  --destination benchmarks/v0.1.0
```

Generation performs an independent seeded regeneration and compares canonical content hashes. Freeze fails unless mandatory gates pass, writes SHA-256 checksums, and refuses to overwrite an existing semantic version.

## Research roadmap

Path A keeps the legacy 109-variable CSLA as non-blocking forensic recovery; no core provenance artifact has been found. Path B sizing-only benchmark v1 is frozen from the approved 16-bit CSLA RTL, pinned NanGate45 Liberty, and deterministic 89-cell mapped netlist. Canonical counts are `N_onehot=231` and `N_compact=142`, with no auxiliary variables. Buffer insertion is deferred to v2 and dynamic power is excluded from v1.

Research is separated into: (1) problem-matched one-hot/compact encoding calibration under RQ-E, (2) main scaling with one frozen compact encoding under RQ-S, and (3) a post-scaling problem-matched encoding cross-check. The archived 6Q/12Q/24Q `pilot_scaling_v1` runs validate only the pipeline because they use different problem instances. See [`docs/research-objectives.md`](docs/research-objectives.md), [`docs/RQ_QAOA_SCALING_SWEET_SPOT.md`](docs/RQ_QAOA_SCALING_SWEET_SPOT.md), and [`docs/BENCHMARK_CONSTRUCTION.md`](docs/BENCHMARK_CONSTRUCTION.md).

## IBM QPU path

`qcb run-qpu` loads fixed parameters from a verified ideal simulator result. Use `--transpile-only` for a no-submission preflight; real submission additionally requires `--confirm-hardware`. Raw Qiskit counts and canonical variable-order counts are both preserved under `results/hardware/`. See [`docs/HARDWARE_EXECUTION.md`](docs/HARDWARE_EXECUTION.md), the first [IBM QPU smoke report](docs/HARDWARE_SMOKE_20260826.md), the [12Q validation](docs/HARDWARE_12Q_PREFLIGHT_20260827.md), and the [24Q preflight](docs/HARDWARE_24Q_PREFLIGHT_20260827.md).

## Development

```bash
make setup
make lint
make test
make smoke
make benchmark
make validate
```

Direct, scaling, and future hybrid protocol notes are in `experiments/` and `protocols/`. Detailed schemas and mathematical conventions are in `docs/`.

Development-only agent and lifecycle files (`CLAUDE.md`, `CONVENTIONS.md`, `specs/`, and `.github/`) remain in the repository but are excluded from source distributions and GitHub source archives.

## Current limitations

v0.1.0 is an infrastructure MVP, not evidence of quantum advantage. Area and delay coefficients are deterministic analytical proxies, not physical post-layout PPA. The core gate uses an ideal Qiskit statevector for the six-variable smoke formulation. Large benchmark instances are generated and solved in decoded classical design space; they are not automatically sent to statevector or QPU execution. IBM QPU execution remains optional and is never claimed unless a real hardware artifact exists.
