"""Independent sizing-objective evaluator for the Path B CSLA benchmark."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SizingEvaluation:
    assignment: tuple[int, ...]
    selected_cells: tuple[str, ...]
    raw_delay_surrogate: float
    raw_area_um2: float
    raw_leakage_nw: float
    normalized_delay: float
    normalized_area: float
    normalized_leakage: float
    physical_objective: float
    feasible: bool = True


def evaluate_sizing_assignment(
    assignment: tuple[int, ...], *, objective_path: Path, coefficients_path: Path
) -> SizingEvaluation:
    """Evaluate one legal option index per instance without using QUBO coefficients."""
    objective = json.loads(objective_path.read_text())
    grouped: defaultdict[str, list[dict[str, str]]] = defaultdict(list)
    with coefficients_path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            grouped[row["instance"]].append(row)
    instances = sorted(grouped)
    if len(assignment) != len(instances):
        raise ValueError(f"expected {len(instances)} sizing choices, got {len(assignment)}")

    selected = []
    for instance, option_index in zip(instances, assignment, strict=True):
        options = sorted(grouped[instance], key=lambda row: int(row["option_index"]))
        if option_index < 0 or option_index >= len(options):
            raise ValueError(f"invalid option {option_index} for {instance}")
        selected.append(options[option_index])

    raw = {
        "delay": sum(float(row["delay_raw"]) for row in selected),
        "area": sum(float(row["area_um2"]) for row in selected),
        "leakage": sum(float(row["leakage_nw"]) for row in selected),
    }
    bounds = objective["normalization"]["bounds"]
    normalized = {
        metric: (raw[metric] - float(bounds[metric]["minimum"])) / float(bounds[metric]["range"])
        for metric in raw
    }
    weights = objective["weights"]
    physical_objective = sum(float(weights[metric]) * normalized[metric] for metric in raw)
    return SizingEvaluation(
        assignment=assignment,
        selected_cells=tuple(row["cell"] for row in selected),
        raw_delay_surrogate=raw["delay"],
        raw_area_um2=raw["area"],
        raw_leakage_nw=raw["leakage"],
        normalized_delay=normalized["delay"],
        normalized_area=normalized["area"],
        normalized_leakage=normalized["leakage"],
        physical_objective=physical_objective,
    )
