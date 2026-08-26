.PHONY: setup test lint smoke benchmark validate build

setup:
	uv sync --all-extras

test:
	uv run pytest

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy src

smoke:
	uv run qcb run-qaoa --benchmark benchmarks/draft/v0.1.0 --protocol configs/qaoa_ideal_smoke.yaml --output results/simulator/smoke
	uv run qcb evaluate --benchmark benchmarks/draft/v0.1.0 --results results/simulator/smoke

benchmark:
	uv run qcb generate --config configs/benchmark_v0.1.yaml --output benchmarks/draft/v0.1.0

validate:
	uv run qcb validate benchmarks/draft/v0.1.0

build:
	uv build
