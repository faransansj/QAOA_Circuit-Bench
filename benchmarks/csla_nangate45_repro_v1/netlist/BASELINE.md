# Deterministic mapped baseline

`run.sh` verifies the pinned Liberty digest, runs the digest-pinned ORFS container, maps the approved RTL with Yosys, runs OpenSTA with `constraints/baseline.sdc`, and writes `baseline_report.json`.

The mapped baseline does not define sizing options, buffer candidates, a QUBO, an active set, or QAOA parameters.
