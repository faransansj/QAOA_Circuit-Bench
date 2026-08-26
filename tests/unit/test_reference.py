import pytest

from conftest import make_problem
from qaoa_circuit_bench.formulations.qubo_builder import build_qubo
from qaoa_circuit_bench.problems.decoder import decode_bitstring
from qaoa_circuit_bench.solvers.exact_design_space import solve_design_space
from qaoa_circuit_bench.solvers.exact_qubo import solve_qubo_exhaustive


def test_design_space_solver_matches_raw_qubo_ground_state():
    problem = make_problem()
    qubo = build_qubo(problem)
    reference = solve_design_space(problem, qubo)
    raw = solve_qubo_exhaustive(qubo)
    assert reference.status == "proven_optimal"
    assert raw.energy == pytest.approx(reference.optimal_qubo_energy)
    decoded = [
        decode_bitstring(bitstring, problem.architectures, 2) for bitstring in raw.bitstrings
    ]
    assert all(
        problem.evaluate(assignment).application_cost == reference.optimal_application_cost
        for assignment in decoded
    )


def test_multiple_optimal_decoded_designs_and_degeneracy():
    problem = make_problem(equal_metrics=True)
    qubo = build_qubo(problem)
    reference = solve_design_space(problem, qubo)
    raw = solve_qubo_exhaustive(qubo)
    assert len(reference.optimal_designs) == 9
    assert reference.ground_state_degeneracy == 9
    assert len(raw.bitstrings) == 9
