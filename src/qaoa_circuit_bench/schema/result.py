"""QAOA / solver execution result schema. Results live ONLY under results/."""

from typing import Literal

from pydantic import BaseModel, Field

RESULT_SCHEMA_VERSION = "1.0"


class SampleCount(BaseModel):
    bitstring: str  # variable 0 leftmost
    count: int = Field(ge=1)


class ProbabilitySample(BaseModel):
    bitstring: str  # variable 0 leftmost
    probability: float = Field(ge=0.0, le=1.0)


class QaoaRunResult(BaseModel):
    schema_version: str = RESULT_SCHEMA_VERSION
    problem_id: str
    formulation_id: str
    engine: str  # e.g. "qaoa-statevector"
    mode: Literal["statevector", "shot"] = "statevector"
    depth_p: int = Field(ge=1)
    num_parameters: int
    optimizer: str
    optimizer_maxiter: int
    num_optimizer_evaluations: int = 0
    shots_per_evaluation: int | None = None
    total_shots: int | None = None
    num_restarts: int = 1
    wall_clock_seconds: float = 0.0
    converged: bool | None = None
    optimal_parameters: list[float] = Field(default_factory=list)
    best_expectation: float | None = None
    best_sampled_feasible_cost: float | None = None
    samples: list[SampleCount] = Field(default_factory=list)
    probabilities: list[ProbabilitySample] = Field(default_factory=list)
    seeds: dict[str, int] = Field(default_factory=dict)
