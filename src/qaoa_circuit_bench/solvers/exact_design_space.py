"""Exact enumeration over feasible decoded designs (3^B, not 2^n)."""

import time

from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
)
from qaoa_circuit_bench.problems.decoder import encode_assignment
from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.schema.reference import DecodedDesign, ReferenceResult


def solve_design_space(
    problem: BlockArchitectureProblem,
    qubo: QuboArtifact,
    *,
    max_candidates: int = 1_000_000,
    tolerance: float = 1e-12,
) -> ReferenceResult:
    designs = problem.feasible_designs()
    if len(designs) > max_candidates:
        return ReferenceResult(
            problem_id=problem.spec.problem_id,
            formulation_id=qubo.formulation_id,
            solver="exact-design-space",
            status="unsolved",
            num_feasible_designs=len(designs),
            proof="candidate limit exceeded; no optimality claim",
        )
    start = time.perf_counter()
    evaluated: list[DecodedDesign] = []
    for assignment in designs:
        metrics = problem.evaluate(assignment)
        bitstring = encode_assignment(assignment, problem.architectures)
        evaluated.append(
            DecodedDesign(
                assignment={str(i): architecture for i, architecture in enumerate(assignment)},
                application_cost=metrics.application_cost,
                qubo_energy=qubo.energy(bitstring),
                raw_area=metrics.raw_area,
                raw_delay=metrics.raw_delay,
            )
        )
    optimum = min(design.application_cost for design in evaluated)
    optimal = [
        design for design in evaluated if abs(design.application_cost - optimum) <= tolerance
    ]
    optimal_energy = min(design.qubo_energy for design in optimal)
    return ReferenceResult(
        problem_id=problem.spec.problem_id,
        formulation_id=qubo.formulation_id,
        solver="exact-design-space",
        status="proven_optimal",
        optimal_designs=optimal,
        ground_state_degeneracy=len(optimal),
        num_feasible_designs=len(evaluated),
        optimal_application_cost=optimum,
        optimal_qubo_energy=optimal_energy,
        solver_runtime_seconds=time.perf_counter() - start,
        proof=f"complete enumeration of {len(evaluated)} feasible decoded designs",
    )
