"""Load canonical benchmark application and formulation artifacts."""

import json
from pathlib import Path

import yaml

from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
    ObjectiveProfile,
)
from qaoa_circuit_bench.schema.problem import ApplicationSpec, ArchitectureMetric
from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.schema.reference import ReferenceResult


def instance_paths(benchmark: Path) -> list[Path]:
    root = benchmark / "instances"
    return sorted(path for path in root.iterdir() if path.is_dir()) if root.exists() else []


def load_problem(instance: Path) -> BlockArchitectureProblem:
    raw_spec = yaml.safe_load((instance / "application/spec.yaml").read_text(encoding="utf-8"))
    raw_metrics = json.loads(
        (instance / "application/architecture_metrics.json").read_text(encoding="utf-8")
    )
    raw_objective = yaml.safe_load(
        (instance / "objectives/balanced_area_delay.yaml").read_text(encoding="utf-8")
    )
    return BlockArchitectureProblem(
        spec=ApplicationSpec.model_validate(raw_spec),
        architectures=list(raw_metrics["architectures"]),
        metrics=[ArchitectureMetric.model_validate(item) for item in raw_metrics["metrics"]],
        transitions=dict(raw_metrics.get("transitions", {})),
        objective=ObjectiveProfile.model_validate(raw_objective),
    )


def load_qubo(instance: Path) -> QuboArtifact:
    return QuboArtifact.from_json(instance / "formulations/qubo_v1/qubo.json")


def load_reference(instance: Path) -> ReferenceResult:
    return ReferenceResult.model_validate_json(
        (instance / "references/exact_solution.json").read_text(encoding="utf-8")
    )
