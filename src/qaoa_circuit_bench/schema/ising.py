"""Canonical Ising artifact independent of Qiskit."""

from typing import Self

from pydantic import BaseModel, Field, model_validator

ISING_SCHEMA_VERSION = "1.0"
BINARY_TO_SPIN_CONVENTION = "x=(1-z)/2"
CONVERTER_VERSION = "1.0"


class IsingCoupling(BaseModel):
    i: int = Field(ge=0)
    j: int = Field(ge=0)
    value: float

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.i >= self.j:
            raise ValueError("Ising coupling requires i < j")
        return self


class IsingArtifact(BaseModel):
    schema_version: str = ISING_SCHEMA_VERSION
    problem_id: str
    formulation_id: str
    convention: str = BINARY_TO_SPIN_CONVENTION
    h: dict[str, float] = Field(default_factory=dict)
    j: list[IsingCoupling] = Field(default_factory=list)
    offset: float
    variable_ordering: list[str]
    source_qubo_sha256: str
    converter_version: str = CONVERTER_VERSION

    def energy(self, spins: list[int] | tuple[int, ...]) -> float:
        if len(spins) != len(self.variable_ordering) or any(spin not in (-1, 1) for spin in spins):
            raise ValueError("spin assignment must contain one -1/+1 value per variable")
        value = self.offset
        value += sum(coef * spins[int(index)] for index, coef in self.h.items())
        value += sum(term.value * spins[term.i] * spins[term.j] for term in self.j)
        return float(value)
