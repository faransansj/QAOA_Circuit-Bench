"""Reference solver contract."""

from typing import Protocol

from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
)
from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.schema.reference import ReferenceResult


class ReferenceSolver(Protocol):
    def solve(
        self, problem: BlockArchitectureProblem, formulation: QuboArtifact
    ) -> ReferenceResult: ...
