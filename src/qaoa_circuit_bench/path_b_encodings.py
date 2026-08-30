"""Canonical one-hot and compact QUBOs for the Path B sizing benchmark."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from qaoa_circuit_bench.schema.qubo import (
    QuadraticTerm,
    QuboArtifact,
    QuboMetadata,
    QuboVariable,
)


def _inputs(
    objective_path: Path, coefficients_path: Path
) -> tuple[dict[str, Any], dict[str, list[dict[str, str]]]]:
    objective = json.loads(objective_path.read_text())
    grouped: defaultdict[str, list[dict[str, str]]] = defaultdict(list)
    with coefficients_path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            grouped[row["instance"]].append(row)
    return objective, {
        instance: sorted(rows, key=lambda row: int(row["option_index"]))
        for instance, rows in sorted(grouped.items())
    }


def build_one_hot_qubo(objective_path: Path, coefficients_path: Path) -> QuboArtifact:
    objective, grouped = _inputs(objective_path, coefficients_path)
    penalty = float(objective["penalty"]["lambda"])
    variables: list[QuboVariable] = []
    linear: dict[str, float] = {}
    quadratic: list[QuadraticTerm] = []
    offset = float(objective["physical_linear_form"]["constant"])

    for instance, options in grouped.items():
        indices = []
        for option in options:
            index = len(variables)
            indices.append(index)
            variables.append(
                QuboVariable(
                    index=index,
                    name=f"{instance}::{option['cell']}",
                )
            )
            linear[str(index)] = float(option["physical_linear_coefficient"]) - penalty
        offset += penalty
        for position, i in enumerate(indices):
            for j in indices[position + 1 :]:
                quadratic.append(QuadraticTerm(i=i, j=j, value=2 * penalty))

    return QuboArtifact(
        problem_id="csla_nangate45_sizing_only_v1",
        formulation_id="one_hot_v1",
        variables=variables,
        linear=linear,
        quadratic=quadratic,
        offset=offset,
        metadata=QuboMetadata(
            num_design_variables=len(variables),
            num_auxiliary_variables=0,
            num_total_variables=len(variables),
            penalty=penalty,
            penalty_strategy="derived_per_instance_omission_bound",
        ),
    )


def build_compact_qubo(objective_path: Path, coefficients_path: Path) -> QuboArtifact:
    objective, grouped = _inputs(objective_path, coefficients_path)
    penalty = float(objective["penalty"]["lambda"])
    variables: list[QuboVariable] = []
    linear: dict[str, float] = {}
    quadratic: list[QuadraticTerm] = []
    offset = float(objective["physical_linear_form"]["constant"])

    for instance, options in grouped.items():
        coefficients = [float(option["physical_linear_coefficient"]) for option in options]
        offset += coefficients[0]
        low = len(variables)
        variables.append(QuboVariable(index=low, name=f"{instance}::code_bit_0"))
        linear[str(low)] = coefficients[1] - coefficients[0]
        if len(options) == 3:
            high = len(variables)
            variables.append(QuboVariable(index=high, name=f"{instance}::code_bit_1"))
            linear[str(high)] = coefficients[2] - coefficients[0]
            quadratic.append(QuadraticTerm(i=low, j=high, value=penalty))
        elif len(options) != 2:
            raise ValueError(f"compact_v1 supports two or three options, got {len(options)}")

    return QuboArtifact(
        problem_id="csla_nangate45_sizing_only_v1",
        formulation_id="compact_v1",
        variables=variables,
        linear={index: value for index, value in linear.items() if value != 0.0},
        quadratic=quadratic,
        offset=offset,
        metadata=QuboMetadata(
            num_design_variables=len(variables),
            num_auxiliary_variables=0,
            num_total_variables=len(variables),
            penalty=penalty,
            penalty_strategy="invalid_11_code_penalty",
        ),
    )
