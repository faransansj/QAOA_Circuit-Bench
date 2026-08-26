"""Reference solution artifact schema."""

from typing import Literal

from pydantic import BaseModel, Field

REFERENCE_SCHEMA_VERSION = "1.0"

SolutionStatus = Literal["proven_optimal", "best_known", "bounded", "unsolved"]


class DecodedDesign(BaseModel):
    """One architecture assignment: block index -> architecture."""

    assignment: dict[str, str]
    application_cost: float
    qubo_energy: float
    raw_area: float
    raw_delay: float


class ReferenceResult(BaseModel):
    schema_version: str = REFERENCE_SCHEMA_VERSION
    problem_id: str
    formulation_id: str
    solver: str
    status: SolutionStatus
    optimal_designs: list[DecodedDesign] = Field(default_factory=list)
    ground_state_degeneracy: int = 0
    num_feasible_designs: int = 0
    optimal_application_cost: float | None = None
    optimal_qubo_energy: float | None = None
    solver_runtime_seconds: float = 0.0
    proof: str | None = None
