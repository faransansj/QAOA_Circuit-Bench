"""qcb command-line interface."""

import importlib.metadata
import tempfile
from pathlib import Path
from typing import Annotated

import typer
import yaml
from rich.console import Console

from qaoa_circuit_bench.dataset.checksums import content_hash, verify_checksums
from qaoa_circuit_bench.dataset.freezer import freeze_benchmark
from qaoa_circuit_bench.dataset.generator import generate_benchmark
from qaoa_circuit_bench.dataset.loader import (
    instance_paths,
    load_problem,
    load_qubo,
    load_reference,
)
from qaoa_circuit_bench.dataset.validator import validate_benchmark
from qaoa_circuit_bench.evaluation.metrics import evaluate_result
from qaoa_circuit_bench.qaoa.config import QaoaConfig
from qaoa_circuit_bench.qaoa.engine import run_qaoa
from qaoa_circuit_bench.schema.benchmark import BenchmarkManifest
from qaoa_circuit_bench.schema.ising import IsingArtifact
from qaoa_circuit_bench.schema.result import QaoaRunResult
from qaoa_circuit_bench.solvers.exact_design_space import solve_design_space
from qaoa_circuit_bench.utils.canonical_json import canonical_dumps, write_json
from qaoa_circuit_bench.utils.provenance import (
    git_commit,
    git_dirty,
    platform_info,
    python_version,
    tool_availability,
)

app = typer.Typer(help="Reproducible QAOA circuit optimization benchmark tools.")
console = Console()


def _require_under(path: Path, root: str) -> None:
    if not path.resolve().is_relative_to(Path(root).resolve()):
        raise typer.BadParameter(f"path must be under {root}/: {path}")


def _package_status(distribution: str) -> dict[str, str]:
    try:
        return {"status": "available", "version": importlib.metadata.version(distribution)}
    except importlib.metadata.PackageNotFoundError:
        return {"status": "unavailable", "reason": f"{distribution} package not installed"}


@app.command()
def doctor() -> None:
    """Report runtime, dependencies, optional tools, and Git provenance."""
    report: dict[str, object] = {
        "python": {"status": "available", "version": python_version()},
        "platform": platform_info(),
        "dependencies": {
            name: _package_status(name)
            for name in ("numpy", "scipy", "pydantic", "qiskit", "qiskit-aer")
        },
        "external_tools": tool_availability(),
        "git": {"commit": git_commit(), "dirty": git_dirty()},
    }
    console.print_json(canonical_dumps(report))


@app.command()
def generate(
    config: Annotated[Path, typer.Option("--config", exists=True, dir_okay=False)],
    output: Annotated[Path, typer.Option("--output")],
) -> None:
    """Generate and determinism-check a draft benchmark."""
    _require_under(output, "benchmarks")
    generate_benchmark(config, output)
    summary = validate_benchmark(output)
    with tempfile.TemporaryDirectory(prefix="qcb-determinism-") as temporary:
        replica = Path(temporary) / "replica"
        generate_benchmark(config, replica)
        validate_benchmark(replica)
        replica_hash = content_hash(replica)
    primary_hash = content_hash(output)
    if primary_hash != replica_hash:
        console.print("independent generation content hashes differ")
        raise typer.Exit(code=1)
    console.print(
        f"generated {output} ({summary.status}); deterministic content hash {primary_hash}"
    )


@app.command("validate")
def validate_command(
    benchmark: Annotated[Path, typer.Argument(exists=True, file_okay=False)],
) -> None:
    """Run mandatory benchmark validation gates."""
    summary = validate_benchmark(benchmark)
    console.print_json(canonical_dumps(summary.model_dump(mode="json")))
    if not summary.mandatory_gates_passed:
        raise typer.Exit(code=1)


@app.command("solve-reference")
def solve_reference(
    benchmark: Annotated[Path, typer.Argument(exists=True, file_okay=False)],
    solver: Annotated[str, typer.Option("--solver")] = "exact-design-space",
) -> None:
    """Recompute exact feasible-design references for a draft benchmark."""
    if solver != "exact-design-space":
        raise typer.BadParameter("supported solver: exact-design-space")
    manifest = BenchmarkManifest.model_validate_json(
        (benchmark / "benchmark_manifest.json").read_text(encoding="utf-8")
    )
    if manifest.status == "frozen":
        raise typer.BadParameter("frozen benchmarks are immutable")
    for instance in instance_paths(benchmark):
        result = solve_design_space(load_problem(instance), load_qubo(instance))
        write_json(instance / "references/exact_solution.json", result.model_dump(mode="json"))
    summary = validate_benchmark(benchmark)
    console.print(f"reference solutions updated; validation {summary.status}")
    if not summary.mandatory_gates_passed:
        raise typer.Exit(code=1)


@app.command("run-qaoa")
def run_qaoa_command(
    benchmark: Annotated[Path, typer.Option("--benchmark", exists=True, file_okay=False)],
    protocol: Annotated[Path, typer.Option("--protocol", exists=True, dir_okay=False)],
    output: Annotated[Path, typer.Option("--output")],
) -> None:
    """Run the smallest benchmark instance with the configured ideal QAOA engine."""
    _require_under(output, "results")
    if output.exists() and any(output.iterdir()):
        raise typer.BadParameter(f"result output is not empty: {output}")
    candidates = instance_paths(benchmark)
    if not candidates:
        raise typer.BadParameter("benchmark has no instances")
    instance = min(candidates, key=lambda path: load_problem(path).spec.bit_width)
    problem = load_problem(instance)
    qubo = load_qubo(instance)
    ising = IsingArtifact.model_validate_json(
        (instance / "formulations/qubo_v1/ising.json").read_text(encoding="utf-8")
    )
    config = QaoaConfig.model_validate(yaml.safe_load(protocol.read_text(encoding="utf-8")))
    result = run_qaoa(problem, qubo, ising, config)
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "qaoa_result.json", result.model_dump(mode="json"))
    write_json(
        output / "run_manifest.json",
        {
            "benchmark_content_hash": content_hash(benchmark),
            "problem_id": problem.spec.problem_id,
            "protocol": config.model_dump(mode="json"),
        },
    )
    console.print(
        f"QAOA result: {output / 'qaoa_result.json'}; expectation {result.best_expectation}"
    )


@app.command()
def evaluate(
    benchmark: Annotated[Path, typer.Option("--benchmark", exists=True, file_okay=False)],
    results: Annotated[Path, typer.Option("--results", exists=True, file_okay=False)],
) -> None:
    """Evaluate QAOA output using decoded application-level metrics."""
    _require_under(results, "results")
    result = QaoaRunResult.model_validate_json(
        (results / "qaoa_result.json").read_text(encoding="utf-8")
    )
    instance = next(path for path in instance_paths(benchmark) if path.name == result.problem_id)
    metrics = evaluate_result(load_problem(instance), result, load_reference(instance))
    write_json(results / "evaluation.json", metrics.model_dump(mode="json"))
    console.print_json(canonical_dumps(metrics.model_dump(mode="json")))


@app.command()
def freeze(
    benchmark: Annotated[Path, typer.Argument(exists=True, file_okay=False)],
    destination: Annotated[Path, typer.Option("--destination")],
) -> None:
    """Freeze a validated benchmark into a new immutable semantic version path."""
    _require_under(benchmark, "benchmarks")
    _require_under(destination, "benchmarks")
    frozen = freeze_benchmark(benchmark, destination)
    failures = verify_checksums(frozen)
    console.print(f"frozen {frozen}; checksum failures: {len(failures)}")


@app.command("content-hash")
def content_hash_command(
    benchmark: Annotated[Path, typer.Argument(exists=True, file_okay=False)],
) -> None:
    """Print the canonical content hash excluding nonessential provenance."""
    console.print(content_hash(benchmark))


if __name__ == "__main__":
    app()
