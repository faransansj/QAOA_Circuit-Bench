"""Independent canonical QUBO artifact schema and operations."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Literal, Self

import numpy as np
from pydantic import BaseModel, Field, model_validator

from qaoa_circuit_bench.utils.canonical_json import canonical_dumps

if TYPE_CHECKING:
    from qaoa_circuit_bench.schema.ising import IsingArtifact

QUBO_SCHEMA_VERSION = "1.0"


class QuboVariable(BaseModel):
    index: int = Field(ge=0)
    name: str
    type: Literal["binary"] = "binary"
    role: Literal["design", "auxiliary"] = "design"


class QuadraticTerm(BaseModel):
    i: int = Field(ge=0)
    j: int = Field(ge=0)
    value: float

    @model_validator(mode="after")
    def upper_triangle(self) -> Self:
        if self.i >= self.j:
            raise ValueError("quadratic terms require i < j")
        return self


class QuboMetadata(BaseModel):
    num_design_variables: int = Field(ge=0)
    num_auxiliary_variables: int = Field(ge=0)
    num_total_variables: int = Field(ge=0)
    penalty: float | None = None
    penalty_strategy: str = "objective_range"
    objective_range: float | None = None
    safety_factor: float = 1.0
    scaling_factor: float = 1.0


class QuboArtifact(BaseModel):
    schema_version: str = QUBO_SCHEMA_VERSION
    problem_id: str
    formulation_id: str
    sense: Literal["minimize"] = "minimize"
    variables: list[QuboVariable]
    linear: dict[str, float] = Field(default_factory=dict)
    quadratic: list[QuadraticTerm] = Field(default_factory=list)
    offset: float = 0.0
    metadata: QuboMetadata

    @model_validator(mode="after")
    def validate_structure(self) -> Self:
        indices = [variable.index for variable in self.variables]
        if indices != list(range(len(self.variables))):
            raise ValueError("variable indices must be contiguous and ordered")
        if self.metadata.num_total_variables != len(self.variables):
            raise ValueError("metadata variable count mismatch")
        valid = set(indices)
        if any(int(index) not in valid for index in self.linear):
            raise ValueError("linear coefficient index out of range")
        pairs = [(term.i, term.j) for term in self.quadratic]
        if len(pairs) != len(set(pairs)):
            raise ValueError("duplicate quadratic terms")
        if any(i not in valid or j not in valid for i, j in pairs):
            raise ValueError("quadratic coefficient index out of range")
        coefficients = [*self.linear.values(), *(term.value for term in self.quadratic)]
        if not all(np.isfinite(value) for value in [self.offset, *coefficients]):
            raise ValueError("QUBO coefficients must be finite")
        return self

    def validate(self) -> None:  # type: ignore[override]
        """Raise if the artifact is invalid (construction already validates)."""
        type(self).model_validate(self.model_dump(mode="json"))

    def energy(self, bitstring: str | list[int] | tuple[int, ...]) -> float:
        bits = [int(bit) for bit in bitstring]
        if len(bits) != len(self.variables) or any(bit not in (0, 1) for bit in bits):
            raise ValueError("bitstring must contain one binary value per variable")
        value = self.offset
        value += sum(coef * bits[int(index)] for index, coef in self.linear.items())
        value += sum(term.value * bits[term.i] * bits[term.j] for term in self.quadratic)
        return float(value)

    def to_dense(self) -> np.ndarray:
        matrix = np.zeros((len(self.variables), len(self.variables)), dtype=float)
        for index, value in self.linear.items():
            matrix[int(index), int(index)] = value
        for term in self.quadratic:
            matrix[term.i, term.j] = term.value
        return matrix

    def to_ising(self) -> IsingArtifact:
        from qaoa_circuit_bench.formulations.ising_converter import qubo_to_ising

        return qubo_to_ising(self)

    def to_json(self, path: Path | None = None) -> str:
        text = canonical_dumps(self.model_dump(mode="json"))
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return text

    @classmethod
    def from_json(cls, source: str | Path) -> Self:
        import json

        text = source.read_text(encoding="utf-8") if isinstance(source, Path) else source
        return cls.model_validate(json.loads(text))
