# Engineering Conventions

## Scope

- MUST preserve the application → formulation → QUBO → Ising → execution → result boundary.
- MUST keep benchmark inputs and solver results in separate trees.
- MUST use explicit stage-specific seeds and deterministic serialization.
- MUST record unavailable external capabilities honestly.

## Python

- Target Python 3.12.
- Use the `src` package layout and type hints.
- Prefer pure functions and standard-library features.
- Use Pydantic only at artifact and trust boundaries.
- Do not use hidden global random state.

## Tests and Preflight

Run `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest && uv build` before integration.
Every non-trivial behavior MUST have a runnable test.
A red reproducible gate MUST be fixed or logged in `specs/bugs/registry.yaml`.

## Git

Use Conventional Commits with an imperative English subject.
Do not commit, push, reset, clean, or rewrite history without explicit user approval.

## Defensive Code

Use timeouts for external processes.
Use graceful degradation for optional Qiskit, Aer, Yosys, ABC, and IBM Runtime capabilities.
Retries and circuit breakers are not required for this local MVP.

## Research Integrity

- NEVER fabricate synthesis, QPU, or verification measurements.
- NEVER call a best-known solution optimal without proof.
- NEVER mutate frozen artifacts.
- NEVER hide failed validation behind warnings.
