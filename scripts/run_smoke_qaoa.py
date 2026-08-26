"""Run the ideal statevector smoke protocol through the public command function."""

from pathlib import Path

from qaoa_circuit_bench.cli import run_qaoa_command

if __name__ == "__main__":
    run_qaoa_command(
        benchmark=Path("benchmarks/draft/v0.1.0"),
        protocol=Path("configs/qaoa_ideal_smoke.yaml"),
        output=Path("results/simulator/smoke"),
    )
