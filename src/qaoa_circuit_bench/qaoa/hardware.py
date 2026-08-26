"""Pure normalization and evaluation for hardware QAOA counts."""

from dataclasses import dataclass

from qaoa_circuit_bench.problems.block_architecture_selection import BlockArchitectureProblem
from qaoa_circuit_bench.problems.decoder import decode_bitstring, is_one_hot
from qaoa_circuit_bench.schema.qubo import QuboArtifact


@dataclass(frozen=True)
class HardwareEvaluation:
    best_sampled_bitstring: str
    best_sampled_qubo_energy: float
    feasible_shots: int
    total_shots: int
    feasible_probability: float
    mean_sampled_qubo_energy: float
    best_feasible_bitstring: str | None
    best_feasible_application_cost: float | None


def normalize_qiskit_counts_bitstring(bitstring: str, width: int) -> str:
    """Map Qiskit's c[n-1]..c[0] display to canonical x[0]..x[n-1]."""
    if len(bitstring) != width or set(bitstring) - {"0", "1"}:
        raise ValueError(f"expected a {width}-bit binary Qiskit count key, got {bitstring!r}")
    return bitstring[::-1]


def normalize_qiskit_counts(counts: dict[str, int], width: int) -> dict[str, int]:
    normalized: dict[str, int] = {}
    for bitstring, count in counts.items():
        if count <= 0:
            raise ValueError("hardware counts must be positive")
        canonical = normalize_qiskit_counts_bitstring(bitstring, width)
        normalized[canonical] = normalized.get(canonical, 0) + count
    if not normalized:
        raise ValueError("hardware counts are empty")
    return dict(sorted(normalized.items()))


def evaluate_hardware_counts(
    problem: BlockArchitectureProblem,
    qubo: QuboArtifact,
    counts: dict[str, int],
) -> HardwareEvaluation:
    total = sum(counts.values())
    if total <= 0:
        raise ValueError("hardware counts are empty")
    energies = {bitstring: qubo.energy(bitstring) for bitstring in counts}
    best = min(counts, key=lambda bitstring: (energies[bitstring], bitstring))
    feasible = [
        bitstring
        for bitstring in counts
        if is_one_hot(bitstring, len(problem.spec.blocks), len(problem.architectures))
    ]
    feasible_shots = sum(counts[bitstring] for bitstring in feasible)
    feasible_costs = {
        bitstring: problem.evaluate(
            decode_bitstring(bitstring, problem.architectures, len(problem.spec.blocks))
        ).application_cost
        for bitstring in feasible
    }
    best_feasible = (
        min(feasible, key=lambda bitstring: (feasible_costs[bitstring], bitstring))
        if feasible
        else None
    )
    return HardwareEvaluation(
        best_sampled_bitstring=best,
        best_sampled_qubo_energy=energies[best],
        feasible_shots=feasible_shots,
        total_shots=total,
        feasible_probability=feasible_shots / total,
        mean_sampled_qubo_energy=sum(
            counts[bitstring] * energies[bitstring] for bitstring in counts
        )
        / total,
        best_feasible_bitstring=best_feasible,
        best_feasible_application_cost=(
            feasible_costs[best_feasible] if best_feasible is not None else None
        ),
    )
