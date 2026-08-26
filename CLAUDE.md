# qaoa-circuit-opt — Claude Code

<!-- BEGIN bigpowers:project -->
## Project
Build a reproducible benchmark for classical adder architecture optimization with QUBO, Ising, exact solvers, and QAOA.

Stack: Python 3.12, uv, Pydantic, NumPy, SciPy, Typer, Qiskit, pytest.

## Commands
| Action | Command |
|---|---|
| Run | `uv run qcb --help` |
| Test | `uv run pytest` |
| Build | `uv build` |
| Lint | `uv run ruff check . && uv run ruff format --check . && uv run mypy src` |
| Preflight | `uv run ruff check . && uv run ruff format --check . && uv run mypy src && uv run pytest && uv build` |

## Architecture
Application problems produce independent formulations, QUBO and Ising artifacts. Solvers produce results only under `results/`.

## Conventions
- Write code, APIs, file names, and research documents in English.
- Use Conventional Commits.
- Store planning and lifecycle state under `specs/`.
- Add one runnable verification command for each implementation task.

## Never
- NEVER represent proxy metrics as measured synthesis metrics.
- NEVER claim optimality without proof.
- NEVER store experiment results under `benchmarks/`.
- NEVER store credentials or fabricate unavailable tool output.
- NEVER modify a frozen benchmark; create a new semantic version.
<!-- END bigpowers:project -->

<!-- BEGIN bigpowers:context-routing -->
## Context Routing
- `src/**` → `CONVENTIONS.md`
- `tests/**` → `CONVENTIONS.md`
- `specs/**` → lifecycle source of truth
<!-- END bigpowers:context-routing -->

<!-- BEGIN bigpowers:learned-preferences -->
## Learned Preferences
- Use Conventional Commits.

## Workspace Facts
- Repository began empty on branch `main` with no commits.
<!-- END bigpowers:learned-preferences -->
