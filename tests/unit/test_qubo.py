import json

import pytest

from conftest import make_problem
from qaoa_circuit_bench.formulations.penalty import exhaustive_penalty_check
from qaoa_circuit_bench.formulations.qubo_builder import build_qubo
from qaoa_circuit_bench.problems.decoder import encode_assignment


def test_valid_assignment_energy_matches_direct_application_objective():
    problem = make_problem()
    qubo = build_qubo(problem)
    for assignment in problem.feasible_designs():
        bitstring = encode_assignment(assignment, problem.architectures)
        assert qubo.energy(bitstring) == pytest.approx(
            problem.evaluate(assignment).application_cost
        )


def test_one_hot_penalty_expansion_and_invalid_assignment():
    problem = make_problem()
    qubo = build_qubo(problem)
    penalty = qubo.metadata.penalty
    assert penalty is not None
    assert qubo.offset == pytest.approx(2 * penalty)
    assert exhaustive_penalty_check(qubo, 2, 3)
    valid = encode_assignment(("rca", "rca"), problem.architectures)
    invalid = "000" + valid[3:]
    objective_of_partial = 0.5
    assert qubo.energy(invalid) == pytest.approx(objective_of_partial + penalty)


def test_transition_coefficient_is_quadratic_and_matches_direct_cost():
    problem = make_problem(transitions={"rca:cla": 0.4})
    qubo = build_qubo(problem)
    bitstring = encode_assignment(("rca", "cla"), problem.architectures)
    assert qubo.energy(bitstring) == pytest.approx(
        problem.evaluate(("rca", "cla")).application_cost
    )
    assert any(term.i == 0 and term.j == 4 for term in qubo.quadratic)


def test_canonical_qubo_json_is_deterministic(tmp_path):
    qubo = build_qubo(make_problem())
    first = qubo.to_json()
    second_path = tmp_path / "qubo.json"
    qubo.to_json(second_path)
    assert first == second_path.read_text()
    assert json.loads(first)["variables"][0]["name"] == "x_b0_rca"
    assert qubo.from_json(first) == qubo
