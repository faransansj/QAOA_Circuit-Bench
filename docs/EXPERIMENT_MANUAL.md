# Experiment Manual

## Direct QAOA

Generate and validate the benchmark, run `configs/qaoa_ideal_smoke.yaml`, then evaluate the result as shown in the README. The smoke protocol uses the smallest six-variable QUBO, ideal statevector mode, `p=1`, and fixed seeds. Compare its decoded metrics with exact-design-space and local-search references.

## Scaling

`configs/qaoa_scaling.yaml` declares width, variable count, interaction count/density, depth, and shot axes. Large statevectors are deliberately not automatic. Record a resource budget before enabling each point, and store every run under a new `results/simulator/<run-id>` directory.

## Hybrid extensions

`protocols/hybrid/` reserves a schema for warm-start, multi-start, local-search initialization, and recursive QAOA studies. These methods are not implemented in v0.1 and must not be reported as executed.

## Backends

The core acceptance backend is ideal Qiskit statevector. Ideal shot mode is available through the QAOA config. Aer noise and IBM QPU studies are future optional protocols. Record noise, transpilation, backend, calibration, queue, shot, and credential-independent job identifiers in result manifests; never store credentials.

## Result discipline

Do not copy QAOA outputs into a benchmark instance. Re-evaluate from immutable benchmark hashes, preserve seeds and budgets, and report failed or unavailable runs honestly.
