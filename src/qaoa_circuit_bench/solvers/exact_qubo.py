"""Generic exhaustive QUBO solver for small artifacts."""

from dataclasses import dataclass
from itertools import product

from qaoa_circuit_bench.schema.qubo import QuboArtifact


@dataclass(frozen=True)
class QuboGroundState:
    energy: float
    bitstrings: list[str]
    proof_status: str = "proven_optimal"


def solve_qubo_exhaustive(
    qubo: QuboArtifact, *, max_variables: int = 24, tolerance: float = 1e-12
) -> QuboGroundState:
    size = len(qubo.variables)
    if size > max_variables:
        raise ValueError(f"QUBO has {size} variables; exhaustive limit is {max_variables}")
    best = float("inf")
    bitstrings: list[str] = []
    for bits in product((0, 1), repeat=size):
        energy = qubo.energy(bits)
        encoded = "".join(str(bit) for bit in bits)
        if energy < best - tolerance:
            best = energy
            bitstrings = [encoded]
        elif abs(energy - best) <= tolerance:
            bitstrings.append(encoded)
    return QuboGroundState(energy=best, bitstrings=bitstrings)
