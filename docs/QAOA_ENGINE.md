# QAOA Engine

For an Ising cost Hamiltonian

```text
H_C = sum_i h_i Z_i + sum_i<j J_ij Z_i Z_j + cI,
```

QAOA starts in `|+>^n`. Each layer applies the cost unitary followed by the X mixer `exp(-i beta sum X)`. The Qiskit adapter implements a Z term with `RZ(2 gamma h)`, a ZZ term with `CX-RZ(2 gamma J)-CX`, and a mixer term with `RX(2 beta)`. The constant does not require a gate but remains in evaluated energies.

The project engine owns parameter initialization, expectation calculation, optimizer accounting, samples, and result schemas. All Qiskit imports are isolated under `qaoa/adapters/qiskit/`. The v0.1 optimizer is COBYLA. Initial angles use a dedicated PCG64DXSM seed; optimizer and shot seeds are recorded separately. A result records depth, `2p` parameters, evaluations, shots, restarts, runtime, convergence status, expectation, probabilities, counts, and best decoded feasible cost.

Statevector mode evaluates exact ideal probabilities. Shot mode samples those ideal probabilities for each objective evaluation and final report. The IBM Runtime adapter binds parameters frozen by this simulator, transpiles a measured circuit, and samples it with `SamplerV2`; it never performs hardware optimization. Simulator and hardware results use separate schemas. IBM credentials and backend availability are not required for CI. See `HARDWARE_EXECUTION.md` for ordering, integrity checks, and submission safety. QAOA success is measured, never forced.
