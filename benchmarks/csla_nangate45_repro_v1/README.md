# Reproducible NanGate45 CSLA sizing benchmark v1

Status: `FROZEN`.

Path B v1 optimizes gate sizing only across 89 mapped instances. Buffer insertion is deferred to v2; dynamic power is excluded. The package does not reuse the legacy 109-variable placeholder registry.

The approved MIT 16-bit CSLA RTL, pinned NanGate45 Liberty binding, deterministic mapped netlist, benchmark-defined synthetic constraints, equal-weight min-max objective, canonical mapped-baseline reference, independent evaluator, one-hot QUBO/Ising, and compact QUBO/Ising are recorded with SHA-256 provenance.

Canonical counts are 231 variables for `one_hot_v1` and 142 variables for frozen `compact_v1`, with no auxiliary variables. Evaluator/QUBO/Ising energy parity, invalid-state handling, extracted exact argmin parity, formal RTL/mapped equivalence, and clean regeneration pass. See `manifest.json` and `validation/gates.json`.

No active-set rule, >32Q parameter protocol, Stage 1 result, or new QPU result is part of this package.
