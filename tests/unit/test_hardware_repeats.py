from pathlib import Path

import pytest

from qaoa_circuit_bench.qaoa.repeats import summarize_hardware_runs
from qaoa_circuit_bench.schema.hardware import (
    HardwareQaoaRunResult,
    TranspilationMetadata,
)


def synthetic_run(
    job_id: str,
    *,
    mean_energy: float,
    feasible_probability: float,
    depth: int = 40,
    backend: str = "SYNTHETIC-backend",
) -> HardwareQaoaRunResult:
    shots = 100
    feasible_shots = round(shots * feasible_probability)
    return HardwareQaoaRunResult(
        problem_id="SYNTHETIC-problem",
        formulation_id="qubo_v1",
        benchmark_digest="a" * 64,
        simulator_result_path="results/simulator/SYNTHETIC/qaoa_result.json",
        simulator_result_sha256="b" * 64,
        backend_name=backend,
        backend_num_qubits=127,
        depth_p=1,
        parameters=[0.1, 0.2],
        shots=shots,
        job_id=job_id,
        transpilation=TranspilationMetadata(
            backend_name=backend,
            backend_num_qubits=127,
            logical_qubits=1,
            physical_qubits=[0],
            initial_layout=[0],
            optimization_level=1,
            transpiler_seed=0,
            transpiled_depth=depth,
            transpiled_size=depth + 1,
            gate_counts={"measure": 1},
            two_qubit_gate_count=0,
        ),
        raw_counts={"0": shots},
        counts={"0": shots},
        best_sampled_bitstring="0",
        best_sampled_qubo_energy=0.0,
        feasible_shots=feasible_shots,
        total_shots=shots,
        feasible_probability=feasible_probability,
        mean_sampled_qubo_energy=mean_energy,
        best_feasible_bitstring="0",
        best_feasible_application_cost=0.5,
        wall_clock_seconds=1.0,
        created_at_utc="2026-01-01T00:00:00+00:00",
        qiskit_version="SYNTHETIC",
        qiskit_ibm_runtime_version="SYNTHETIC",
        git_commit="c" * 40,
        git_dirty=False,
    )


def test_repeat_summary_reports_values_mean_and_sample_standard_deviation():
    summary = summarize_hardware_runs(
        [
            synthetic_run("SYNTHETIC-job-1", mean_energy=2.0, feasible_probability=0.4),
            synthetic_run("SYNTHETIC-job-2", mean_energy=4.0, feasible_probability=0.6, depth=44),
        ],
        [Path("results/hardware/SYNTHETIC-1"), Path("results/hardware/SYNTHETIC-2")],
    )
    assert summary.run_count == 2
    assert summary.mean_sampled_qubo_energy.mean == pytest.approx(3.0)
    assert summary.mean_sampled_qubo_energy.sample_stddev == pytest.approx(2**0.5)
    assert summary.feasible_probability.mean == pytest.approx(0.5)
    assert summary.transpiled_depth.values == [40.0, 44.0]
    assert summary.clean_git_runs == 2


def test_repeat_summary_rejects_mismatched_protocol_and_duplicate_jobs():
    first = synthetic_run("SYNTHETIC-job", mean_energy=2.0, feasible_probability=0.4)
    mismatch = synthetic_run(
        "SYNTHETIC-job-2",
        mean_energy=2.0,
        feasible_probability=0.4,
        backend="SYNTHETIC-other-backend",
    )
    with pytest.raises(ValueError, match="backend_name"):
        summarize_hardware_runs([first, mismatch], [Path("one"), Path("two")])
    with pytest.raises(ValueError, match="job_id"):
        summarize_hardware_runs([first, first], [Path("one"), Path("two")])
