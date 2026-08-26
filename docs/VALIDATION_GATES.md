# Validation Gates

Freeze requires every mandatory gate:

- **A — Schema:** manifest, instance, QUBO, Ising, and reference artifacts validate.
- **B — Determinism:** generation is repeated independently and canonical content hashes match. Timestamps, Git state, and runtimes are excluded from this comparison.
- **C — Circuit:** deterministic interfaces and arithmetic-oracle records pass; optional formal status is explicit.
- **D — QUBO:** ordering, indices, finite coefficients, no duplicate pairs, decoder behavior, and penalty sufficiency pass.
- **E — QUBO/Ising:** all small bitstrings have equal energies within `1e-10`.
- **F — Reference:** feasible-design optimum equals the decoded raw-QUBO ground state on small instances.
- **G — Layout:** no experiment result appears under benchmarks, no benchmark instance appears under results, and artifacts contain no local absolute path or credential signature.
- **H — Freeze:** status and time are frozen and every SHA-256 checksum verifies.

`unavailable` is acceptable only for capabilities configured as optional, such as Yosys formal equivalence. A required failure is never downgraded to a warning. `qcb freeze` refuses a failed draft and refuses to replace an existing version.
