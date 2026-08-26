"""Generate the configured v0.1 benchmark draft."""

import argparse
from pathlib import Path

from qaoa_circuit_bench.dataset.generator import generate_benchmark
from qaoa_circuit_bench.dataset.validator import validate_benchmark


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/benchmark_v0.1.yaml"))
    parser.add_argument("--output", type=Path, default=Path("benchmarks/draft/v0.1.0"))
    args = parser.parse_args()
    generate_benchmark(args.config, args.output)
    summary = validate_benchmark(args.output)
    if not summary.mandatory_gates_passed:
        raise SystemExit("benchmark validation failed")


if __name__ == "__main__":
    main()
