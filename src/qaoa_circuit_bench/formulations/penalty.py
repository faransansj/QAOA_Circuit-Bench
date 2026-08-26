"""Constraint penalty selection and validation."""

from dataclasses import dataclass
from itertools import product

from qaoa_circuit_bench.schema.qubo import QuboArtifact


@dataclass(frozen=True)
class PenaltyRationale:
    strategy: str
    objective_range_bound: float
    epsilon: float
    safety_factor: float
    penalty: float


def objective_range_penalty(
    linear: list[float], quadratic: list[float], safety_factor: float, epsilon: float = 1e-9
) -> PenaltyRationale:
    if safety_factor <= 1.0:
        raise ValueError("penalty safety factor must be greater than one")
    # Triangle-inequality bound covers signed coefficients without enumerating 2^n states.
    objective_range = sum(abs(value) for value in [*linear, *quadratic])
    penalty = safety_factor * (objective_range + epsilon)
    return PenaltyRationale(
        strategy="objective_range",
        objective_range_bound=objective_range,
        epsilon=epsilon,
        safety_factor=safety_factor,
        penalty=penalty,
    )


def exhaustive_penalty_check(
    qubo: QuboArtifact, num_blocks: int, num_architectures: int, max_variables: int = 18
) -> bool:
    if len(qubo.variables) > max_variables:
        raise ValueError("exhaustive penalty validation variable limit exceeded")
    feasible: list[float] = []
    invalid: list[float] = []
    for bits in product((0, 1), repeat=len(qubo.variables)):
        energy = qubo.energy(bits)
        valid = all(
            sum(bits[start : start + num_architectures]) == 1
            for start in range(0, len(bits), num_architectures)
        )
        (feasible if valid else invalid).append(energy)
    return bool(feasible and invalid and min(invalid) > min(feasible))
