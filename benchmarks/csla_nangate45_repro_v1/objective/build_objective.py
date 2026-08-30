"""Build the frozen sizing-only physical objective from pinned artifacts."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"
LIB = ROOT / "benchmarks/csla4_nangate45_v1/library/NangateOpenCellLibrary_typical.lib"
MAPPING = PKG / "mapping/search_space_enumeration.json"
ENDPOINT_PATHS = PKG / "objective/endpoint_paths.txt"


def blocks(text: str, pattern: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for match in re.finditer(pattern, text, re.MULTILINE):
        depth = 1
        index = match.end()
        while depth and index < len(text):
            depth += (text[index] == "{") - (text[index] == "}")
            index += 1
        found.append((match.group(1), text[match.end() : index - 1]))
    return found


def scalar(body: str, name: str) -> float:
    match = re.search(rf"(?m)^\s*{name}\s*:\s*([0-9.eE+-]+)\s*;", body)
    if not match:
        raise ValueError(f"missing Liberty {name}")
    return float(match.group(1))


def delay_proxy(body: str) -> float:
    values: list[float] = []
    for _, table in blocks(body, r"^\s*(cell_(?:rise|fall))\s*\([^)]*\)\s*\{"):
        for value_list in re.findall(r"values\s*\((.*?)\)\s*;", table, re.DOTALL):
            for raw in re.findall(r'"([^"]+)"', value_list):
                values.extend(float(value) for value in raw.replace("\\", "").split(","))
    if not values:
        raise ValueError("missing Liberty cell_rise/cell_fall values")
    return max(values)


def endpoint_frequency(text: str) -> tuple[int, Counter[str]]:
    segments = re.split(r"(?m)^BEGIN_ENDPOINT ([^\n]+)\n", text)
    endpoints = segments[1::2]
    reports = segments[2::2]
    if len(endpoints) != 18:
        raise ValueError(f"expected 18 output endpoints, found {len(endpoints)}")
    counts: Counter[str] = Counter()
    for report in reports:
        counts.update(set(re.findall(r"\b(_[0-9]+_)/[^\s]+\s+\([^\n)]+\)", report)))
    return len(endpoints), counts


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    mapping = json.loads(MAPPING.read_text())
    liberty = dict(blocks(LIB.read_text(), r"^\s*cell\s*\(\s*([^\s)]+)\s*\)\s*\{"))
    endpoint_count, path_counts = endpoint_frequency(ENDPOINT_PATHS.read_text())
    metrics = {
        cell: {
            "area_um2": scalar(body, "area"),
            "leakage_nw": scalar(body, "cell_leakage_power"),
            "delay_proxy_ns": delay_proxy(body),
        }
        for cell, body in liberty.items()
        if re.search(r"(?m)^\s*cell_leakage_power\s*:", body)
        and re.search(r"(?m)^\s*area\s*:", body)
        and re.search(r"(?m)^\s*cell_(?:rise|fall)\s*\(", body)
    }

    rows: list[dict[str, object]] = []
    for instance in mapping["instances"]:
        name = instance["instance"]
        criticality = path_counts[name] / endpoint_count
        for option_index, cell in enumerate(instance["legal_sizing_options"]):
            cell_metrics = metrics[cell]
            rows.append(
                {
                    "instance": name,
                    "family": instance["family"],
                    "option_index": option_index,
                    "cell": cell,
                    "is_baseline": cell == instance["current_cell"],
                    "endpoint_path_frequency": criticality,
                    "delay_raw": criticality * cell_metrics["delay_proxy_ns"],
                    **cell_metrics,
                }
            )

    grouped: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault(str(row["instance"]), []).append(row)
    bounds = {}
    raw_keys = {"delay": "delay_raw", "area": "area_um2", "leakage": "leakage_nw"}
    for metric, key in raw_keys.items():
        bounds[metric] = {
            "minimum": sum(min(float(row[key]) for row in options) for options in grouped.values()),
            "maximum": sum(max(float(row[key]) for row in options) for options in grouped.values()),
        }
        bounds[metric]["range"] = bounds[metric]["maximum"] - bounds[metric]["minimum"]
        if bounds[metric]["range"] <= 0:
            raise ValueError(f"zero {metric} normalization range")

    weights = {"delay": 1 / 3, "area": 1 / 3, "leakage": 1 / 3}
    constant = 0.0
    for metric in raw_keys:
        constant -= weights[metric] * bounds[metric]["minimum"] / bounds[metric]["range"]
    for row in rows:
        coefficient = 0.0
        for metric, key in raw_keys.items():
            coefficient += weights[metric] * float(row[key]) / bounds[metric]["range"]
        row["physical_linear_coefficient"] = coefficient

    baseline_raw = {
        metric: sum(float(row[key]) for row in rows if row["is_baseline"])
        for metric, key in raw_keys.items()
    }
    baseline_normalized = {
        metric: (baseline_raw[metric] - bounds[metric]["minimum"]) / bounds[metric]["range"]
        for metric in raw_keys
    }
    baseline_objective = sum(weights[metric] * baseline_normalized[metric] for metric in raw_keys)
    maximum_missing_choice_advantage = max(
        min(float(row["physical_linear_coefficient"]) for row in options)
        for options in grouped.values()
    )
    numerical_margin = max(1e-9, maximum_missing_choice_advantage * 1e-9)
    penalty = maximum_missing_choice_advantage + numerical_margin

    objective = {
        "schema_version": 1,
        "objective_id": "sizing_only_minmax_equal_v1",
        "status": "FROZEN_OBJECTIVE_SEMANTICS",
        "scope": "objective/scope_v1.json",
        "minimize": True,
        "formula": "(D_norm + A_norm + L_norm) / 3 + one_hot_penalty",
        "metrics": {
            "delay": {
                "definition": (
                    "sum(endpoint_path_frequency(instance) * "
                    "max_Liberty_cell_arc_table_value(selected_cell))"
                ),
                "kind": "frozen additive criticality surrogate",
                "not_claimed_as": "STA critical-path delay",
                "actual_sta_role": "independent validation metric only",
            },
            "area": {"definition": "sum selected-cell Liberty area", "unit": "um^2"},
            "leakage": {
                "definition": "sum selected-cell Liberty cell_leakage_power",
                "unit": "nW",
            },
            "dynamic_power": {"included": False, "weight": 0.0},
        },
        "criticality": {
            "definition": "number of baseline per-output worst paths containing instance / 18",
            "endpoint_count": endpoint_count,
            "source": "objective/endpoint_paths.txt",
        },
        "normalization": {
            "method": "legal-space independent-option min-max",
            "formula": "(metric - legal_minimum) / (legal_maximum - legal_minimum)",
            "bounds": bounds,
        },
        "weights": weights,
        "physical_linear_form": {
            "constant": constant,
            "coefficient_column": "physical_linear_coefficient",
        },
        "penalty": {
            "constraint": "exactly one option per sizing instance",
            "form": "lambda * (sum(options_for_instance) - 1)^2",
            "derivation": (
                "largest per-instance minimum option coefficient plus a deterministic "
                "1e-9 relative-or-absolute numerical margin; this dominates omission "
                "benefit, while positive physical coefficients make extra choices "
                "non-beneficial"
            ),
            "maximum_missing_choice_advantage": maximum_missing_choice_advantage,
            "numerical_margin": numerical_margin,
            "lambda": penalty,
        },
        "baseline": {
            "raw": baseline_raw,
            "normalized": baseline_normalized,
            "physical_objective": baseline_objective,
        },
        "sources_sha256": {
            "liberty": sha256(LIB),
            "mapping": sha256(MAPPING),
            "endpoint_paths": sha256(ENDPOINT_PATHS),
        },
        "option_registry": "objective/option_coefficients.csv",
        "freeze_policy": (
            "weights, normalization, criticality, and penalty cannot change after result "
            "observation; changes require a new benchmark version"
        ),
    }
    (PKG / "objective/objective_v1.json").write_text(
        json.dumps(objective, indent=2, sort_keys=True) + "\n"
    )
    with (PKG / "objective/option_coefficients.csv").open("w", newline="") as stream:
        fieldnames = list(rows[0])
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
