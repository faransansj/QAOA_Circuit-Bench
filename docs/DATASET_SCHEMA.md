# Dataset Schema

A benchmark root contains:

- `benchmark_manifest.json`: name, semantic version, status, domain, package/Git/environment provenance, instance count, and freeze time.
- `seed_manifest.json`: independent PCG64DXSM seeds for generation, candidates, splits, QAOA initialization, optimizer, shots, noise, and transpilation.
- `generation_config.yaml`: complete generator input.
- `validation_summary.json`: gate status and provenance-insensitive content hash.
- `checksums.sha256`: present only after freeze; hashes every other frozen file.
- `splits/*.txt`: deterministic instance IDs.

Each `instances/<problem_id>/` contains:

- `application/spec.yaml`: canonical adder width, carry behavior, baseline, and contiguous blocks.
- `application/design_space.json`: architecture labels and feasible design count.
- `application/architecture_metrics.json`: raw analytical proxy values, source, and optional transitions.
- `application/decoder.json`: one-hot ordering.
- `circuits/*.v`: deterministic synthesizable generators and an exact-reference mixed design.
- `objectives/*.yaml`: weights for each objective profile.
- `formulations/qubo_v1/qubo.json`: SDK-independent sparse upper-triangular QUBO.
- `formulations/qubo_v1/ising.json`: `h`, `J`, offset, convention, ordering, converter version, and source hash.
- `formulations/qubo_v1/penalties.json`: objective-range bound and safety factor.
- `references/exact_solution.json`: proof status and all optimal decoded designs.
- `references/classical_baselines.json`: explicitly seeded heuristic reference.
- `references/verification.json`: `passed`, `failed`, `unavailable`, or `not_run` records.

QAOA run and evaluation schemas are Pydantic-validated but are written only to `results/`. JSON uses sorted keys, finite numeric values, UTF-8, and stable separators.
