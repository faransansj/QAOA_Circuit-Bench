# Reproducibility

All stochastic stages have distinct seeds: instance generation, candidate generation, split assignment, QAOA parameter initialization, classical optimizer, shot sampling, noise simulation, and transpilation. NumPy `Generator(PCG64DXSM(seed))` is used explicitly; no global RNG is mutated.

`uv.lock` pins the Python dependency graph and its SHA-256 is stored in the benchmark manifest. The runtime Python version, platform, package version, Git commit when available, and dirty state are recorded. Python 3.12 is the v0.1 compatibility target.

Canonical JSON rejects NaN and infinity, sorts keys, uses stable separators, and appends one newline. The determinism content hash includes relative paths and canonicalized file content while excluding non-scientific timestamps, Git state, and measured runtimes. Generation creates a second independent dataset and compares this hash.

Freeze copies a passing draft, changes its manifest to `frozen`, records UTC freeze time, hashes every file, and verifies the checksum list. Frozen content is immutable by policy and detectable by checksum. Changes require a new semantic version.
