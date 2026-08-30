# Canonical v1 reference

The deterministic mapped baseline is the v1 reference assignment. Each of the 89 mapped instances selects its current X1 cell in bytewise lexical instance order. `build_reference.py` constructs an immutable option-index tuple at the evaluator boundary and records it as JSON.

`qaoa_circuit_bench.path_b_evaluator` independently evaluates selected-cell area, leakage, frozen delay surrogate, normalization, and physical objective without importing or calling QUBO code. Actual baseline STA timing remains a separate validation metric.
