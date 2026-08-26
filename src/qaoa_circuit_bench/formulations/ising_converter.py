"""QUBO to Ising conversion using x=(1-z)/2."""

from collections import defaultdict

from qaoa_circuit_bench.schema.ising import IsingArtifact, IsingCoupling
from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.utils.canonical_json import canonical_bytes
from qaoa_circuit_bench.utils.hashing import sha256_bytes


def qubo_to_ising(qubo: QuboArtifact) -> IsingArtifact:
    h: dict[int, float] = defaultdict(float)
    offset = qubo.offset
    for raw_index, value in qubo.linear.items():
        index = int(raw_index)
        h[index] -= value / 2.0
        offset += value / 2.0
    couplings: list[IsingCoupling] = []
    for term in qubo.quadratic:
        coupling = term.value / 4.0
        couplings.append(IsingCoupling(i=term.i, j=term.j, value=coupling))
        h[term.i] -= coupling
        h[term.j] -= coupling
        offset += coupling
    return IsingArtifact(
        problem_id=qubo.problem_id,
        formulation_id=qubo.formulation_id,
        h={str(index): value for index, value in sorted(h.items()) if value != 0.0},
        j=couplings,
        offset=offset,
        variable_ordering=[variable.name for variable in qubo.variables],
        source_qubo_sha256=sha256_bytes(canonical_bytes(qubo.model_dump(mode="json"))),
    )


def verify_energy_equality(
    qubo: QuboArtifact, ising: IsingArtifact, tolerance: float = 1e-10
) -> bool:
    if len(qubo.variables) > 24:
        raise ValueError("energy equality enumeration limited to 24 variables")
    for value in range(1 << len(qubo.variables)):
        bits = [int(bit) for bit in f"{value:0{len(qubo.variables)}b}"]
        spins = [1 - 2 * bit for bit in bits]
        if abs(qubo.energy(bits) - ising.energy(spins)) > tolerance:
            return False
    return True
