"""Application-level evaluation metrics for solver distributions."""

from pydantic import BaseModel

from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
)
from qaoa_circuit_bench.problems.decoder import decode_bitstring, encode_assignment, is_one_hot
from qaoa_circuit_bench.schema.reference import ReferenceResult
from qaoa_circuit_bench.schema.result import QaoaRunResult


class EvaluationMetrics(BaseModel):
    problem_id: str
    best_feasible_application_cost: float | None
    mean_feasible_application_cost: float | None
    feasibility_probability: float
    optimal_design_probability: float
    epsilon_optimal_probability: float
    absolute_optimality_gap: float | None
    normalized_regret: float | None
    raw_area: float | None
    raw_delay: float | None
    normalized_area: float | None
    normalized_delay: float | None
    qaoa_expectation_value: float | None


def evaluate_result(
    problem: BlockArchitectureProblem,
    result: QaoaRunResult,
    reference: ReferenceResult,
    *,
    epsilon: float = 0.01,
) -> EvaluationMetrics:
    probabilities = {sample.bitstring: sample.probability for sample in result.probabilities}
    if not probabilities and result.samples:
        total = sum(sample.count for sample in result.samples)
        probabilities = {sample.bitstring: sample.count / total for sample in result.samples}
    feasible: list[tuple[float, float, tuple[str, ...]]] = []
    for bitstring, probability in probabilities.items():
        if is_one_hot(bitstring, len(problem.spec.blocks), len(problem.architectures)):
            assignment = decode_bitstring(
                bitstring, problem.architectures, len(problem.spec.blocks)
            )
            feasible.append(
                (probability, problem.evaluate(assignment).application_cost, assignment)
            )
    feasible_probability = sum(probability for probability, _, _ in feasible)
    best_cost = min((cost for _, cost, _ in feasible), default=None)
    mean_cost = (
        sum(probability * cost for probability, cost, _ in feasible) / feasible_probability
        if feasible_probability > 0
        else None
    )
    optimum = reference.optimal_application_cost
    optimal_bitstrings = {
        encode_assignment(
            tuple(design.assignment[str(index)] for index in range(len(problem.spec.blocks))),
            problem.architectures,
        )
        for design in reference.optimal_designs
    }
    optimal_probability = sum(probabilities.get(bitstring, 0.0) for bitstring in optimal_bitstrings)
    epsilon_probability = (
        sum(probability for probability, cost, _ in feasible if cost <= optimum + epsilon)
        if optimum is not None
        else 0.0
    )
    absolute_gap = best_cost - optimum if best_cost is not None and optimum is not None else None
    baseline_cost = problem.evaluate(
        [problem.spec.baseline_architecture] * len(problem.spec.blocks)
    ).application_cost
    denominator = baseline_cost - optimum if optimum is not None else 0.0
    regret = absolute_gap / denominator if absolute_gap is not None and denominator > 0 else None
    best_metrics = None
    if best_cost is not None:
        best_assignment = next(assignment for _, cost, assignment in feasible if cost == best_cost)
        best_metrics = problem.evaluate(best_assignment)
    return EvaluationMetrics(
        problem_id=result.problem_id,
        best_feasible_application_cost=best_cost,
        mean_feasible_application_cost=mean_cost,
        feasibility_probability=feasible_probability,
        optimal_design_probability=optimal_probability,
        epsilon_optimal_probability=epsilon_probability,
        absolute_optimality_gap=absolute_gap,
        normalized_regret=regret,
        raw_area=best_metrics.raw_area if best_metrics else None,
        raw_delay=best_metrics.raw_delay if best_metrics else None,
        normalized_area=best_metrics.normalized_area if best_metrics else None,
        normalized_delay=best_metrics.normalized_delay if best_metrics else None,
        qaoa_expectation_value=result.best_expectation,
    )
