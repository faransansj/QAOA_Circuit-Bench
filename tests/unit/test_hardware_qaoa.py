import itertools

import pytest
from qiskit import QuantumCircuit

from conftest import make_problem
from qaoa_circuit_bench.formulations.qubo_builder import build_qubo
from qaoa_circuit_bench.problems.decoder import encode_assignment
from qaoa_circuit_bench.qaoa.adapters.qiskit.circuit import (
    bind_qaoa_parameters,
    build_parameterized_circuit,
)
from qaoa_circuit_bench.qaoa.hardware import (
    evaluate_hardware_counts,
    normalize_qiskit_counts,
    normalize_qiskit_counts_bitstring,
)
from qaoa_circuit_bench.schema.hardware import (
    HardwareQaoaRunResult,
    TranspilationMetadata,
)
from qaoa_circuit_bench.schema.ising import IsingArtifact


def tiny_ising():
    return IsingArtifact(
        problem_id="tiny",
        formulation_id="qubo_v1",
        h={"0": 1.0},
        offset=0.0,
        variable_ordering=["x0"],
        source_qubo_sha256="0" * 64,
    )


def test_parameter_binding_uses_interleaved_gamma_beta_order():
    circuit = build_parameterized_circuit(tiny_ising(), depth_p=2)
    bound = bind_qaoa_parameters(circuit, 2, [0.1, 0.2, 0.3, 0.4])
    rotations = [
        float(instruction.operation.params[0])
        for instruction in bound.data
        if instruction.operation.name in {"rz", "rx"}
    ]
    assert rotations == pytest.approx([0.2, 0.4, 0.6, 0.8])
    assert not bound.parameters


def test_parameter_binding_rejects_invalid_length():
    with pytest.raises(ValueError, match="expected 4"):
        bind_qaoa_parameters(QuantumCircuit(1), 2, [0.1, 0.2])


def test_all_six_qubit_basis_states_normalize_to_variable_zero_leftmost():
    for canonical_bits in itertools.product("01", repeat=6):
        canonical = "".join(canonical_bits)
        qiskit_key = canonical[::-1]
        assert normalize_qiskit_counts_bitstring(qiskit_key, 6) == canonical
    with pytest.raises(ValueError, match="6-bit"):
        normalize_qiskit_counts_bitstring("10 01", 6)


def test_counts_evaluation_keeps_infeasible_samples_and_reports_feasible_best():
    problem = make_problem()
    qubo = build_qubo(problem)
    feasible = encode_assignment(("rca", "rca"), problem.architectures)
    infeasible = "0" * len(qubo.variables)
    counts = {feasible: 3, infeasible: 1}
    evaluation = evaluate_hardware_counts(problem, qubo, counts)
    assert evaluation.total_shots == 4
    assert evaluation.feasible_shots == 3
    assert evaluation.feasible_probability == pytest.approx(0.75)
    assert evaluation.mean_sampled_qubo_energy == pytest.approx(
        (3 * qubo.energy(feasible) + qubo.energy(infeasible)) / 4
    )
    assert evaluation.best_feasible_bitstring == feasible
    assert normalize_qiskit_counts({feasible[::-1]: 3, infeasible[::-1]: 1}, 6) == counts


def test_hardware_result_serializes_without_simulator_schema_mixing():
    transpilation = TranspilationMetadata(
        backend_name="SYNTHETIC-fake",
        backend_num_qubits=7,
        logical_qubits=1,
        physical_qubits=[2],
        initial_layout=[2],
        optimization_level=1,
        transpiler_seed=0,
        transpiled_depth=2,
        transpiled_size=3,
        gate_counts={"rz": 1, "measure": 1},
        two_qubit_gate_count=0,
    )
    result = HardwareQaoaRunResult(
        problem_id="tiny",
        formulation_id="qubo_v1",
        benchmark_digest="a" * 64,
        simulator_result_path="results/simulator/tiny/qaoa_result.json",
        simulator_result_sha256="b" * 64,
        backend_name="SYNTHETIC-fake",
        backend_num_qubits=7,
        depth_p=1,
        parameters=[0.1, 0.2],
        shots=2,
        job_id="SYNTHETIC-job",
        transpilation=transpilation,
        raw_counts={"0": 2},
        counts={"0": 2},
        best_sampled_bitstring="0",
        best_sampled_qubo_energy=0.0,
        feasible_shots=0,
        total_shots=2,
        feasible_probability=0.0,
        mean_sampled_qubo_energy=0.0,
        wall_clock_seconds=0.1,
        created_at_utc="2026-01-01T00:00:00+00:00",
        qiskit_version="SYNTHETIC",
        qiskit_ibm_runtime_version="SYNTHETIC",
    )
    assert HardwareQaoaRunResult.model_validate_json(result.model_dump_json()) == result
