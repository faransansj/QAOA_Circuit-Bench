import pytest

from conftest import make_problem
from qaoa_circuit_bench.evaluation.metrics import evaluate_result
from qaoa_circuit_bench.formulations.qubo_builder import build_qubo
from qaoa_circuit_bench.problems.decoder import encode_assignment
from qaoa_circuit_bench.schema.result import ProbabilitySample, QaoaRunResult
from qaoa_circuit_bench.solvers.exact_design_space import solve_design_space


def test_optimal_probability_sums_all_optimal_decoded_designs():
    problem = make_problem(equal_metrics=True)
    qubo = build_qubo(problem)
    reference = solve_design_space(problem, qubo)
    first = encode_assignment(("rca", "rca"), problem.architectures)
    second = encode_assignment(("cla", "csla"), problem.architectures)
    result = QaoaRunResult(
        problem_id=problem.spec.problem_id,
        formulation_id="qubo_v1",
        engine="test",
        depth_p=1,
        num_parameters=2,
        optimizer="COBYLA",
        optimizer_maxiter=1,
        probabilities=[
            ProbabilitySample(bitstring=first, probability=0.3),
            ProbabilitySample(bitstring=second, probability=0.2),
            ProbabilitySample(bitstring="000000", probability=0.5),
        ],
    )
    metrics = evaluate_result(problem, result, reference)
    assert metrics.feasibility_probability == pytest.approx(0.5)
    assert metrics.optimal_design_probability == pytest.approx(0.5)
    assert metrics.normalized_regret is None
    assert metrics.absolute_optimality_gap == pytest.approx(0.0)
