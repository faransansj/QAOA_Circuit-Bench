"""QUBO formulation for block architecture selection."""

from collections import defaultdict

from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
)
from qaoa_circuit_bench.problems.decoder import variable_index
from qaoa_circuit_bench.schema.qubo import (
    QuadraticTerm,
    QuboArtifact,
    QuboMetadata,
    QuboVariable,
)

from .penalty import objective_range_penalty


def build_qubo(
    problem: BlockArchitectureProblem,
    *,
    formulation_id: str = "qubo_v1",
    safety_factor: float = 2.0,
) -> QuboArtifact:
    architectures = problem.architectures
    num_architectures = len(architectures)
    num_blocks = len(problem.spec.blocks)
    baseline_area, baseline_delay = problem.baseline()
    variables = [
        QuboVariable(
            index=variable_index(block.index, architecture_index, num_architectures),
            name=f"x_b{block.index}_{architecture}",
        )
        for block in problem.spec.blocks
        for architecture_index, architecture in enumerate(architectures)
    ]
    objective_linear = [0.0] * len(variables)
    objective_quadratic: dict[tuple[int, int], float] = defaultdict(float)
    for block in problem.spec.blocks:
        for architecture_index, architecture in enumerate(architectures):
            metric = problem.metric(architecture, block.width)
            index = variable_index(block.index, architecture_index, num_architectures)
            objective_linear[index] = (
                problem.objective.area_weight * metric.area / baseline_area
                + problem.objective.delay_weight * metric.delay / baseline_delay
            )
    for adjacent_block in range(num_blocks - 1):
        for left_index, left in enumerate(architectures):
            for right_index, right in enumerate(architectures):
                transition = problem.transitions.get(f"{left}:{right}", 0.0)
                if transition:
                    i = variable_index(adjacent_block, left_index, num_architectures)
                    j = variable_index(adjacent_block + 1, right_index, num_architectures)
                    objective_quadratic[(i, j)] += (
                        problem.objective.delay_weight * transition / baseline_delay
                    )
    rationale = objective_range_penalty(
        objective_linear,
        list(objective_quadratic.values()),
        safety_factor,
    )
    linear = list(objective_linear)
    quadratic = defaultdict(float, objective_quadratic)
    offset = 0.0
    for block_index in range(num_blocks):
        offset += rationale.penalty
        indices = [
            variable_index(block_index, architecture_index, num_architectures)
            for architecture_index in range(num_architectures)
        ]
        for index in indices:
            linear[index] -= rationale.penalty
        for position, i in enumerate(indices):
            for j in indices[position + 1 :]:
                quadratic[(i, j)] += 2.0 * rationale.penalty
    terms = [
        QuadraticTerm(i=i, j=j, value=value)
        for (i, j), value in sorted(quadratic.items())
        if value != 0.0
    ]
    return QuboArtifact(
        problem_id=problem.spec.problem_id,
        formulation_id=formulation_id,
        variables=variables,
        linear={str(index): value for index, value in enumerate(linear) if value != 0.0},
        quadratic=terms,
        offset=offset,
        metadata=QuboMetadata(
            num_design_variables=len(variables),
            num_auxiliary_variables=0,
            num_total_variables=len(variables),
            penalty=rationale.penalty,
            objective_range=rationale.objective_range_bound,
            safety_factor=rationale.safety_factor,
        ),
    )
