import math

import pytest

from conftest import make_problem
from qaoa_circuit_bench.formulations.qubo_builder import build_qubo
from qaoa_circuit_bench.problems.decoder import is_one_hot
from qaoa_circuit_bench.qaoa.adapters.qiskit.circuit import build_parameterized_circuit
from qaoa_circuit_bench.qaoa.config import QaoaConfig
from qaoa_circuit_bench.qaoa.engine import run_qaoa
from qaoa_circuit_bench.schema.result import QaoaRunResult


def config(mode="statevector"):
    return QaoaConfig(
        mode=mode,
        depth_p=1,
        max_iterations=5,
        shots=128,
        qaoa_parameter_initialization_seed=11,
        classical_optimizer_seed=12,
        shot_sampling_seed=13,
    )


def test_parameter_count_qubits_expectation_and_seed_reproducibility():
    problem = make_problem()
    qubo = build_qubo(problem)
    ising = qubo.to_ising()
    circuit = build_parameterized_circuit(ising, depth_p=1)
    assert circuit.num_qubits == len(qubo.variables)
    assert len(circuit.parameters) == 2
    first = run_qaoa(problem, qubo, ising, config())
    second = run_qaoa(problem, qubo, ising, config())
    assert first.num_parameters == 2
    assert first.best_expectation == second.best_expectation
    assert first.optimal_parameters == second.optimal_parameters
    assert first.best_expectation is not None and math.isfinite(first.best_expectation)
    QaoaRunResult.model_validate(first.model_dump())


def test_statevector_can_omit_exponential_probability_payload():
    problem = make_problem()
    qubo = build_qubo(problem)
    full = run_qaoa(problem, qubo, qubo.to_ising(), config())
    compact_config = config().model_copy(update={"persist_probabilities": False})
    compact = run_qaoa(problem, qubo, qubo.to_ising(), compact_config)
    assert compact.probabilities == []
    assert compact.best_expectation == pytest.approx(full.best_expectation)
    assert compact.optimal_parameters == pytest.approx(full.optimal_parameters)


def test_shot_result_counts_and_bitstrings_are_valid():
    problem = make_problem()
    qubo = build_qubo(problem)
    result = run_qaoa(problem, qubo, qubo.to_ising(), config("shot"))
    assert sum(sample.count for sample in result.samples) == 128
    assert result.total_shots == (result.num_optimizer_evaluations + 1) * 128
    assert all(len(sample.bitstring) == len(qubo.variables) for sample in result.samples)
    assert any(is_one_hot(sample.bitstring, 2, 3) for sample in result.samples if sample.count > 0)
