"""Seeded classical one-bit-flip local search baseline."""

from dataclasses import dataclass

import numpy as np

from qaoa_circuit_bench.schema.qubo import QuboArtifact


@dataclass(frozen=True)
class LocalSearchResult:
    bitstring: str
    energy: float
    evaluations: int
    status: str = "best_known"


def solve_local_search(qubo: QuboArtifact, *, seed: int, restarts: int = 16) -> LocalSearchResult:
    rng = np.random.Generator(np.random.PCG64DXSM(seed))
    best_bits = ""
    best_energy = float("inf")
    evaluations = 0
    for _ in range(restarts):
        bits = rng.integers(0, 2, size=len(qubo.variables)).tolist()
        energy = qubo.energy(bits)
        evaluations += 1
        improved = True
        while improved:
            improved = False
            for index in range(len(bits)):
                candidate = bits.copy()
                candidate[index] ^= 1
                candidate_energy = qubo.energy(candidate)
                evaluations += 1
                if candidate_energy < energy:
                    bits, energy, improved = candidate, candidate_energy, True
                    break
        if energy < best_energy:
            best_bits = "".join(str(bit) for bit in bits)
            best_energy = energy
    return LocalSearchResult(best_bits, best_energy, evaluations)
