"""Validate a benchmark directory."""

import argparse
from pathlib import Path

from qaoa_circuit_bench.dataset.validator import validate_benchmark


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("benchmark", type=Path)
    args = parser.parse_args()
    summary = validate_benchmark(args.benchmark)
    print(summary.model_dump_json(indent=2))
    if not summary.mandatory_gates_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
