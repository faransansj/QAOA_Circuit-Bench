"""Canonical block-architecture selection application problem."""

from itertools import product
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from qaoa_circuit_bench.schema.problem import ARCHITECTURES, ApplicationSpec, ArchitectureMetric

ObjectiveId = Literal["area_only", "delay_only", "balanced_area_delay"]


class ObjectiveProfile(BaseModel):
    id: ObjectiveId
    area_weight: float = Field(ge=0)
    delay_weight: float = Field(ge=0)

    @model_validator(mode="after")
    def has_weight(self) -> "ObjectiveProfile":
        if self.area_weight + self.delay_weight <= 0:
            raise ValueError("objective weights cannot both be zero")
        return self


class DesignMetrics(BaseModel):
    raw_area: float
    raw_delay: float
    normalized_area: float
    normalized_delay: float
    application_cost: float
    metric_source: str = "analytical_proxy"


class BlockArchitectureProblem(BaseModel):
    """Application-level problem independent from any optimization encoding."""

    spec: ApplicationSpec
    architectures: list[str] = Field(default_factory=lambda: list(ARCHITECTURES))
    metrics: list[ArchitectureMetric]
    transitions: dict[str, float] = Field(default_factory=dict)
    objective: ObjectiveProfile

    @model_validator(mode="after")
    def complete_metrics(self) -> "BlockArchitectureProblem":
        available = {(metric.architecture, metric.width) for metric in self.metrics}
        required = {
            (architecture, block.width)
            for architecture in self.architectures
            for block in self.spec.blocks
        }
        missing = sorted(required - available)
        if missing:
            raise ValueError(f"missing architecture metrics: {missing}")
        return self

    def metric(self, architecture: str, width: int) -> ArchitectureMetric:
        return next(
            metric
            for metric in self.metrics
            if metric.architecture == architecture and metric.width == width
        )

    def baseline(self) -> tuple[float, float]:
        assignment = [self.spec.baseline_architecture] * len(self.spec.blocks)
        return self.raw_metrics(assignment)

    def raw_metrics(self, assignment: list[str] | tuple[str, ...]) -> tuple[float, float]:
        self.validate_assignment(assignment)
        area = sum(
            self.metric(architecture, block.width).area
            for architecture, block in zip(assignment, self.spec.blocks, strict=True)
        )
        delay = sum(
            self.metric(architecture, block.width).delay
            for architecture, block in zip(assignment, self.spec.blocks, strict=True)
        )
        delay += sum(
            self.transitions.get(f"{left}:{right}", 0.0)
            for left, right in zip(assignment, assignment[1:], strict=False)
        )
        return float(area), float(delay)

    def evaluate(self, assignment: list[str] | tuple[str, ...]) -> DesignMetrics:
        area, delay = self.raw_metrics(assignment)
        baseline_area, baseline_delay = self.baseline()
        normalized_area = area / baseline_area
        normalized_delay = delay / baseline_delay
        cost = (
            self.objective.area_weight * normalized_area
            + self.objective.delay_weight * normalized_delay
        )
        return DesignMetrics(
            raw_area=area,
            raw_delay=delay,
            normalized_area=normalized_area,
            normalized_delay=normalized_delay,
            application_cost=cost,
        )

    def feasible_designs(self) -> list[tuple[str, ...]]:
        return list(product(self.architectures, repeat=len(self.spec.blocks)))

    def validate_assignment(self, assignment: list[str] | tuple[str, ...]) -> None:
        if len(assignment) != len(self.spec.blocks):
            raise ValueError("one architecture is required per block")
        if any(architecture not in self.architectures for architecture in assignment):
            raise ValueError("unknown architecture in assignment")


def analytical_proxy_metrics(widths: set[int]) -> list[ArchitectureMetric]:
    """Return declared proxy metrics; these are not synthesis measurements."""
    values: list[ArchitectureMetric] = []
    for width in sorted(widths):
        costs = {
            "rca": (float(width), float(width)),
            "cla": (1.2 * width, 1.0 + 0.5 * (width - 1).bit_length()),
            "csla": (1.6 * width, 1.0 + 0.5 * width),
        }
        values.extend(
            ArchitectureMetric(
                architecture=architecture,
                width=width,
                area=costs[architecture][0],
                delay=costs[architecture][1],
            )
            for architecture in ARCHITECTURES
        )
    return values
