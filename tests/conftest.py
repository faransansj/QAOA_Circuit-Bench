from pathlib import Path

import yaml

from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
    ObjectiveProfile,
    analytical_proxy_metrics,
)
from qaoa_circuit_bench.schema.problem import ApplicationSpec, make_blocks


def make_problem(
    *, transitions: dict[str, float] | None = None, equal_metrics: bool = False
) -> BlockArchitectureProblem:
    spec = ApplicationSpec(
        problem_id="test_n4_b2",
        bit_width=4,
        blocks=make_blocks([2, 2]),
    )
    metrics = analytical_proxy_metrics({2})
    if equal_metrics:
        metrics = [metric.model_copy(update={"area": 2.0, "delay": 2.0}) for metric in metrics]
    return BlockArchitectureProblem(
        spec=spec,
        metrics=metrics,
        transitions=transitions or {},
        objective=ObjectiveProfile(id="balanced_area_delay", area_weight=0.5, delay_weight=0.5),
    )


def write_small_config(path: Path) -> Path:
    config = yaml.safe_load(Path("configs/benchmark_v0.1.yaml").read_text())
    config["instances"]["bit_widths"] = [4]
    config["instances"]["block_layouts"] = {4: [2, 2]}
    path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    return path
