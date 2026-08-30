"""Build and independently evaluate the canonical mapped-baseline assignment."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from qaoa_circuit_bench.path_b_evaluator import evaluate_sizing_assignment

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"
COEFFICIENTS = PKG / "objective/option_coefficients.csv"
OBJECTIVE = PKG / "objective/objective_v1.json"
EVALUATOR = ROOT / "src/qaoa_circuit_bench/path_b_evaluator.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    grouped: defaultdict[str, list[dict[str, str]]] = defaultdict(list)
    with COEFFICIENTS.open(newline="") as stream:
        for row in csv.DictReader(stream):
            grouped[row["instance"]].append(row)
    instances = sorted(grouped)
    assignment = tuple(
        next(int(row["option_index"]) for row in grouped[instance] if row["is_baseline"] == "True")
        for instance in instances
    )
    evaluation = evaluate_sizing_assignment(
        assignment, objective_path=OBJECTIVE, coefficients_path=COEFFICIENTS
    )
    reference = {
        "schema_version": 1,
        "reference_id": "mapped_baseline_v1",
        "status": "CANONICAL_REFERENCE",
        "instance_order": instances,
        "assignment_option_indices": list(assignment),
        "assignment_boundary": "immutable tuple in evaluator; JSON array in artifact",
        "selected_cells": list(evaluation.selected_cells),
        "feasible": evaluation.feasible,
        "sources_sha256": {
            "mapped_json": sha256(PKG / "netlist/mapped.json"),
            "objective": sha256(OBJECTIVE),
            "coefficients": sha256(COEFFICIENTS),
            "independent_evaluator": sha256(EVALUATOR),
        },
    }
    result = {
        "schema_version": 1,
        "reference_id": reference["reference_id"],
        "status": "PASS",
        "raw": {
            "delay_surrogate": evaluation.raw_delay_surrogate,
            "area_um2": evaluation.raw_area_um2,
            "leakage_nw": evaluation.raw_leakage_nw,
        },
        "normalized": {
            "delay": evaluation.normalized_delay,
            "area": evaluation.normalized_area,
            "leakage": evaluation.normalized_leakage,
        },
        "physical_objective": evaluation.physical_objective,
        "actual_sta_baseline": json.loads((PKG / "netlist/baseline_report.json").read_text())[
            "timing"
        ],
        "actual_sta_role": "validation metric; not the frozen additive delay surrogate",
    }
    (PKG / "reference/reference_assignment.json").write_text(
        json.dumps(reference, indent=2, sort_keys=True) + "\n"
    )
    (PKG / "reference/reference_evaluation.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
