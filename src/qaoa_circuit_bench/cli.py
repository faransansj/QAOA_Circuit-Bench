"""qcb command-line interface."""

import importlib.metadata
import json
import tempfile
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

import typer
import yaml
from pydantic import BaseModel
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
from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
)
from qaoa_circuit_bench.qaoa.config import QaoaConfig
from qaoa_circuit_bench.qaoa.engine import run_qaoa
from qaoa_circuit_bench.qaoa.hardware import (
    evaluate_hardware_counts,
    normalize_qiskit_counts,
)
from qaoa_circuit_bench.qaoa.repeats import (
    hardware_repeat_report,
    summarize_hardware_runs,
)
from qaoa_circuit_bench.schema.benchmark import BenchmarkManifest
from qaoa_circuit_bench.schema.hardware import HardwareQaoaRunResult
from qaoa_circuit_bench.schema.ising import IsingArtifact
from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.schema.result import QaoaRunResult
from qaoa_circuit_bench.solvers.exact_design_space import solve_design_space
from qaoa_circuit_bench.utils.canonical_json import canonical_bytes, canonical_dumps, write_json
from qaoa_circuit_bench.utils.hashing import sha256_bytes, sha256_file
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


@dataclass(frozen=True)
class _VerifiedQpuInputs:
    problem: BlockArchitectureProblem
    qubo: QuboArtifact
    ising: IsingArtifact
    simulator_result: QaoaRunResult
    benchmark_digest: str
    simulator_result_sha256: str


def _artifact_sha256(artifact: BaseModel) -> str:
    return sha256_bytes(canonical_bytes(artifact.model_dump(mode="json")))


def _load_verified_qpu_inputs(benchmark: Path, result_path: Path) -> _VerifiedQpuInputs:
    manifest = BenchmarkManifest.model_validate_json(
        (benchmark / "benchmark_manifest.json").read_text(encoding="utf-8")
    )
    if manifest.status != "frozen":
        raise typer.BadParameter("QPU execution requires a frozen benchmark")
    checksum_failures = verify_checksums(benchmark)
    if checksum_failures:
        raise typer.BadParameter(f"frozen benchmark checksum failure: {checksum_failures[0]}")
    validation = json.loads((benchmark / "validation_summary.json").read_text(encoding="utf-8"))
    if not validation.get("mandatory_gates_passed"):
        raise typer.BadParameter("frozen benchmark validation gates did not pass")
    benchmark_digest = content_hash(benchmark)
    if validation.get("content_hash") != benchmark_digest:
        raise typer.BadParameter("frozen benchmark digest does not match validation summary")

    simulator = QaoaRunResult.model_validate_json(result_path.read_text(encoding="utf-8"))
    if simulator.engine != "qiskit-statevector" or simulator.mode != "statevector":
        raise typer.BadParameter("--result must come from ideal statevector optimization")
    if len(simulator.optimal_parameters) != 2 * simulator.depth_p:
        raise typer.BadParameter("simulator result has invalid optimal_parameters")
    if simulator.best_expectation is None:
        raise typer.BadParameter("simulator result has no optimized expectation")
    source_manifest_path = result_path.parent / "run_manifest.json"
    if not source_manifest_path.is_file():
        raise typer.BadParameter("simulator run_manifest.json is missing")
    source = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    simulator_result_sha256 = sha256_file(result_path)
    if source.get("qaoa_result_sha256") != simulator_result_sha256:
        raise typer.BadParameter("simulator result checksum does not match run manifest")
    if source.get("benchmark_content_hash") != benchmark_digest:
        raise typer.BadParameter(
            "simulator parameters were not produced from this frozen benchmark"
        )

    matches = [path for path in instance_paths(benchmark) if path.name == simulator.problem_id]
    if len(matches) != 1:
        raise typer.BadParameter("simulator problem_id is absent or ambiguous in benchmark")
    instance = matches[0]
    problem = load_problem(instance)
    qubo = load_qubo(instance)
    ising = IsingArtifact.model_validate_json(
        (instance / "formulations/qubo_v1/ising.json").read_text(encoding="utf-8")
    )
    qubo_sha256 = _artifact_sha256(qubo)
    ising_sha256 = _artifact_sha256(ising)
    if not (
        simulator.formulation_id
        == qubo.formulation_id
        == ising.formulation_id
        == source.get("formulation_id")
        and simulator.problem_id == qubo.problem_id == ising.problem_id
        and source.get("problem_id") == simulator.problem_id
        and source.get("qubo_sha256") == qubo_sha256 == ising.source_qubo_sha256
        and source.get("ising_sha256") == ising_sha256
    ):
        raise typer.BadParameter("simulator/QUBO/Ising identity verification failed")
    return _VerifiedQpuInputs(
        problem=problem,
        qubo=qubo,
        ising=ising,
        simulator_result=simulator,
        benchmark_digest=benchmark_digest,
        simulator_result_sha256=simulator_result_sha256,
    )


@app.command()
def doctor() -> None:
    """Report runtime, dependencies, optional tools, and Git provenance."""
    report: dict[str, object] = {
        "python": {"status": "available", "version": python_version()},
        "platform": platform_info(),
        "dependencies": {
            name: _package_status(name)
            for name in (
                "numpy",
                "scipy",
                "pydantic",
                "qiskit",
                "qiskit-aer",
                "qiskit-ibm-runtime",
            )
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
    problem_id: Annotated[str | None, typer.Option("--problem-id")] = None,
) -> None:
    """Run a selected benchmark instance, defaulting to the smallest."""
    _require_under(output, "results")
    if output.exists() and any(output.iterdir()):
        raise typer.BadParameter(f"result output is not empty: {output}")
    candidates = instance_paths(benchmark)
    if not candidates:
        raise typer.BadParameter("benchmark has no instances")
    if problem_id is None:
        instance = min(candidates, key=lambda path: load_problem(path).spec.bit_width)
    else:
        matches = [path for path in candidates if path.name == problem_id]
        if len(matches) != 1:
            raise typer.BadParameter(f"problem_id not found: {problem_id}")
        instance = matches[0]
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
            "formulation_id": qubo.formulation_id,
            "qubo_sha256": sha256_bytes(canonical_bytes(qubo.model_dump(mode="json"))),
            "ising_sha256": sha256_bytes(canonical_bytes(ising.model_dump(mode="json"))),
            "qaoa_result_sha256": sha256_file(output / "qaoa_result.json"),
            "protocol": config.model_dump(mode="json"),
        },
    )
    console.print(
        f"QAOA result: {output / 'qaoa_result.json'}; expectation {result.best_expectation}"
    )


@app.command("run-qpu")
def run_qpu_command(
    benchmark: Annotated[Path, typer.Option("--benchmark", exists=True, file_okay=False)],
    result_path: Annotated[Path, typer.Option("--result", exists=True, dir_okay=False)],
    backend_name: Annotated[str, typer.Option("--backend")],
    output: Annotated[Path, typer.Option("--output")],
    shots: Annotated[int, typer.Option("--shots", min=1)] = 4096,
    optimization_level: Annotated[int, typer.Option("--optimization-level", min=0, max=3)] = 1,
    transpiler_seed: Annotated[int, typer.Option("--transpiler-seed")] = 0,
    transpile_only: Annotated[bool, typer.Option("--transpile-only")] = False,
    confirm_hardware: Annotated[bool, typer.Option("--confirm-hardware")] = False,
) -> None:
    """Bind frozen simulator parameters, transpile, and optionally sample an IBM QPU."""
    _require_under(benchmark, "benchmarks")
    _require_under(result_path, "results")
    _require_under(output, "results/hardware")
    if output.exists() and any(output.iterdir()):
        raise typer.BadParameter(f"result output is not empty: {output}")
    if not transpile_only and not confirm_hardware:
        raise typer.BadParameter("QPU submission requires --confirm-hardware")

    verified = _load_verified_qpu_inputs(benchmark, result_path)
    source_git_commit = git_commit()
    source_git_dirty = git_dirty()
    from qaoa_circuit_bench.qaoa.adapters.qiskit.runtime import (
        load_ibm_backend,
        prepare_hardware_circuit,
        run_sampler,
    )

    backend = load_ibm_backend(backend_name)
    prepared = prepare_hardware_circuit(
        verified.ising,
        verified.simulator_result.depth_p,
        verified.simulator_result.optimal_parameters,
        backend,
        optimization_level=optimization_level,
        transpiler_seed=transpiler_seed,
    )
    portable_result_path = result_path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    preview = {
        "benchmark_digest": verified.benchmark_digest,
        "simulator_result_path": portable_result_path,
        "simulator_result_sha256": verified.simulator_result_sha256,
        "depth_p": verified.simulator_result.depth_p,
        "parameters": verified.simulator_result.optimal_parameters,
        "simulator_expectation": verified.simulator_result.best_expectation,
        "shots": shots,
        "transpilation": prepared.metadata.model_dump(mode="json"),
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "transpilation.json", preview)
    console.print_json(canonical_dumps(preview))
    if transpile_only:
        console.print(f"transpile-only preview: {output / 'transpilation.json'}; no job submitted")
        return

    job_id, raw_counts, wall_clock_seconds, qpu_seconds = run_sampler(prepared, backend, shots)
    write_json(
        output / "counts.json",
        {
            "raw_qiskit_counts": raw_counts,
            "canonical_counts": None,
            "ordering": "normalization pending",
        },
    )
    counts = normalize_qiskit_counts(raw_counts, len(verified.qubo.variables))
    write_json(
        output / "counts.json",
        {
            "raw_qiskit_counts": raw_counts,
            "canonical_counts": counts,
            "ordering": "Qiskit c[n-1]..c[0] reversed to canonical x[0]..x[n-1]",
        },
    )
    evaluation = evaluate_hardware_counts(verified.problem, verified.qubo, counts)
    simulator_expectation = verified.simulator_result.best_expectation
    assert simulator_expectation is not None
    energy_gap = evaluation.mean_sampled_qubo_energy - simulator_expectation
    hardware_result = HardwareQaoaRunResult(
        problem_id=verified.qubo.problem_id,
        formulation_id=verified.qubo.formulation_id,
        benchmark_digest=verified.benchmark_digest,
        simulator_result_path=portable_result_path,
        simulator_result_sha256=verified.simulator_result_sha256,
        backend_name=prepared.metadata.backend_name,
        backend_num_qubits=prepared.metadata.backend_num_qubits,
        depth_p=verified.simulator_result.depth_p,
        parameters=verified.simulator_result.optimal_parameters,
        shots=shots,
        job_id=job_id,
        transpilation=prepared.metadata,
        raw_counts=raw_counts,
        counts=counts,
        wall_clock_seconds=wall_clock_seconds,
        qpu_execution_seconds=qpu_seconds,
        simulator_expectation=simulator_expectation,
        energy_gap=energy_gap,
        created_at_utc=datetime.now(UTC).isoformat(),
        qiskit_version=importlib.metadata.version("qiskit"),
        qiskit_ibm_runtime_version=importlib.metadata.version("qiskit-ibm-runtime"),
        git_commit=source_git_commit,
        git_dirty=source_git_dirty,
        **asdict(evaluation),
    )
    write_json(output / "run.json", hardware_result.model_dump(mode="json"))
    write_json(
        output / "evaluation.json",
        {
            **asdict(evaluation),
            "simulator_expectation": simulator_expectation,
            "energy_gap": energy_gap,
        },
    )
    console.print(f"IBM Runtime job {job_id}; hardware result: {output / 'run.json'}")


@app.command("summarize-qpu-repeats")
def summarize_qpu_repeats_command(
    runs: Annotated[list[Path], typer.Option("--run", exists=True, file_okay=False)],
    output: Annotated[Path, typer.Option("--output")],
) -> None:
    """Aggregate comparable hardware runs without modifying their raw artifacts."""
    _require_under(output, "results/hardware")
    if output.exists() and any(output.iterdir()):
        raise typer.BadParameter(f"result output is not empty: {output}")
    for run in runs:
        _require_under(run, "results/hardware")
    results = [
        HardwareQaoaRunResult.model_validate_json((run / "run.json").read_text(encoding="utf-8"))
        for run in runs
    ]
    portable_runs = [
        Path(run.resolve().relative_to(Path.cwd().resolve()).as_posix()) for run in runs
    ]
    summary = summarize_hardware_runs(results, portable_runs)
    output.mkdir(parents=True, exist_ok=True)
    summary_path = output / "summary.json"
    report_path = output / "report.md"
    write_json(summary_path, summary.model_dump(mode="json"))
    report_path.write_text(hardware_repeat_report(summary), encoding="utf-8")
    (output / "checksums.sha256").write_text(
        "\n".join(f"{sha256_file(path)}  {path.name}" for path in (report_path, summary_path))
        + "\n",
        encoding="utf-8",
    )
    console.print(f"QPU repeat summary: {summary_path}; runs {summary.run_count}")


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
