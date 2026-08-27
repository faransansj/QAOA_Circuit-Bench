"""Aggregate comparable IBM QPU runs without altering source artifacts."""

from collections.abc import Sequence
from pathlib import Path
from statistics import mean, stdev

from qaoa_circuit_bench.schema.hardware import (
    HardwareQaoaRunResult,
    HardwareRepeatSummary,
    MetricSummary,
)
from qaoa_circuit_bench.utils.canonical_json import canonical_bytes
from qaoa_circuit_bench.utils.hashing import sha256_bytes


def _metric(values: Sequence[float]) -> MetricSummary | None:
    if not values:
        return None
    items = [float(value) for value in values]
    return MetricSummary(
        values=items,
        mean=mean(items),
        sample_stddev=stdev(items) if len(items) > 1 else None,
        minimum=min(items),
        maximum=max(items),
    )


def _required_metric(values: Sequence[float]) -> MetricSummary:
    result = _metric(values)
    if result is None:
        raise ValueError("required repeat metric is empty")
    return result


def _signature(run: HardwareQaoaRunResult) -> dict[str, object]:
    return {
        "problem_id": run.problem_id,
        "formulation_id": run.formulation_id,
        "benchmark_digest": run.benchmark_digest,
        "simulator_result_sha256": run.simulator_result_sha256,
        "backend_name": run.backend_name,
        "depth_p": run.depth_p,
        "parameters": tuple(run.parameters),
        "shots": run.shots,
        "optimization_level": run.transpilation.optimization_level,
        "transpiler_seed": run.transpilation.transpiler_seed,
    }


def hardware_repeat_report(summary: HardwareRepeatSummary) -> str:
    def value(metric: MetricSummary | None) -> str:
        if metric is None:
            return "unavailable"
        deviation = "n/a" if metric.sample_stddev is None else str(metric.sample_stddev)
        return f"{metric.mean} (sample stddev: {deviation})"

    return "\n".join(
        [
            "# IBM QPU repeat summary",
            "",
            f"- Runs: {summary.run_count}",
            f"- Backend: `{summary.backend_name}`",
            f"- Problem: `{summary.problem_id}`",
            f"- Benchmark digest: `{summary.benchmark_digest}`",
            f"- Shots per run: {summary.shots}",
            f"- Clean Git runs: {summary.clean_git_runs}/{summary.run_count}",
            "",
            "| Metric | Mean (sample standard deviation) |",
            "|---|---:|",
            f"| Mean sampled QUBO energy | {value(summary.mean_sampled_qubo_energy)} |",
            f"| Feasible probability | {value(summary.feasible_probability)} |",
            f"| Best feasible application cost | {value(summary.best_feasible_application_cost)} |",
            f"| Transpiled depth | {value(summary.transpiled_depth)} |",
            f"| Two-qubit gate count | {value(summary.two_qubit_gate_count)} |",
            "",
            "This summary measures repeatability only. It is not evidence of quantum "
            "advantage or physical PPA.",
            "",
        ]
    )


def summarize_hardware_runs(
    runs: Sequence[HardwareQaoaRunResult], run_paths: Sequence[Path]
) -> HardwareRepeatSummary:
    if not runs or len(runs) != len(run_paths):
        raise ValueError("runs and run_paths must have the same nonzero length")
    expected = _signature(runs[0])
    for run in runs[1:]:
        actual = _signature(run)
        for field, value in expected.items():
            if actual[field] != value:
                raise ValueError(f"hardware repeat mismatch: {field}")
    job_ids = [run.job_id for run in runs]
    if len(job_ids) != len(set(job_ids)):
        raise ValueError("hardware repeat job_id values must be unique")
    feasible_costs = [
        run.best_feasible_application_cost
        for run in runs
        if run.best_feasible_application_cost is not None
    ]
    readout_errors = [
        run.transpilation.mean_readout_error
        for run in runs
        if run.transpilation.mean_readout_error is not None
    ]
    two_qubit_errors = [
        run.transpilation.mean_two_qubit_gate_error
        for run in runs
        if run.transpilation.mean_two_qubit_gate_error is not None
    ]
    return HardwareRepeatSummary(
        run_count=len(runs),
        run_paths=[path.as_posix() for path in run_paths],
        run_digests=[sha256_bytes(canonical_bytes(run.model_dump(mode="json"))) for run in runs],
        job_ids=job_ids,
        problem_id=runs[0].problem_id,
        formulation_id=runs[0].formulation_id,
        benchmark_digest=runs[0].benchmark_digest,
        simulator_result_sha256=runs[0].simulator_result_sha256,
        backend_name=runs[0].backend_name,
        depth_p=runs[0].depth_p,
        parameters=runs[0].parameters,
        shots=runs[0].shots,
        optimization_level=runs[0].transpilation.optimization_level,
        transpiler_seed=runs[0].transpilation.transpiler_seed,
        clean_git_runs=sum(run.git_dirty is False for run in runs),
        runs_with_feasible_solution=len(feasible_costs),
        mean_sampled_qubo_energy=_required_metric([run.mean_sampled_qubo_energy for run in runs]),
        feasible_probability=_required_metric([run.feasible_probability for run in runs]),
        best_feasible_application_cost=_metric(feasible_costs),
        transpiled_depth=_required_metric(
            [float(run.transpilation.transpiled_depth) for run in runs]
        ),
        two_qubit_gate_count=_required_metric(
            [float(run.transpilation.two_qubit_gate_count) for run in runs]
        ),
        mean_readout_error=_metric(readout_errors),
        mean_two_qubit_gate_error=_metric(two_qubit_errors),
    )
