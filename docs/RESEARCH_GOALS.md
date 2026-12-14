# Research Goals

The benchmark is designed to test these questions with application-level metrics:

1. How does QAOA quality change as QUBO size increases?
2. How do interaction density and coefficient range affect QAOA?
3. How much variable, coupling, and energy-scale overhead comes from constraint encoding?
4. How does QAOA depth `p` affect solution quality and circuit depth?
5. How does transpilation overhead change executable performance?
6. Does better QUBO energy correspond to a better decoded circuit?
7. How do feasibility probability and optimal-design probability respond to penalty scaling?
8. When exact proof is unavailable, how stable are bounded and best-known comparisons across seeds?

Version 0.1 establishes infrastructure and validation. It does not test quantum advantage. Its generated QUBOs currently separate into independent three-variable one-hot blocks, so increasing their variable count does not establish increasing optimization difficulty. Later studies should preregister instance selection, split use, optimizer budgets, backend criteria, and statistical aggregation before observing final evaluation outcomes.

## Next priorities

1. Guard exact enumeration before allocation and add a structure-aware classical baseline.
2. Verify emitted Verilog against the arithmetic specification.
3. Introduce justified application coupling in a new benchmark version, retaining strong classical comparisons.
4. Consider larger QPU studies only after those evidence gates pass.

The repository execution plan and acceptance checks live in [`DESIGN_PLAN_LATEST.md`](../specs/tech-architecture/DESIGN_PLAN_LATEST.md). Frozen benchmarks and historical results remain unchanged. This lifecycle plan is repository-only and is excluded from packaged source archives.
