"""Build canonical one-hot and compact sizing registries and QUBOs."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from qaoa_circuit_bench.path_b_encodings import build_compact_qubo, build_one_hot_qubo

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"
OBJECTIVE = PKG / "objective/objective_v1.json"
COEFFICIENTS = PKG / "objective/option_coefficients.csv"
ENCODER = ROOT / "src/qaoa_circuit_bench/path_b_encodings.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    grouped: defaultdict[str, list[dict[str, str]]] = defaultdict(list)
    with COEFFICIENTS.open(newline="") as stream:
        for row in csv.DictReader(stream):
            grouped[row["instance"]].append(row)
    ordered = {
        instance: sorted(rows, key=lambda row: int(row["option_index"]))
        for instance, rows in sorted(grouped.items())
    }

    one_hot = build_one_hot_qubo(OBJECTIVE, COEFFICIENTS)
    compact = build_compact_qubo(OBJECTIVE, COEFFICIENTS)
    one_hot_path = PKG / "qubo/one_hot_v1/qubo.json"
    compact_path = PKG / "qubo/compact_v1/qubo.json"
    one_hot.to_json(one_hot_path)
    compact.to_json(compact_path)

    one_hot_registry = {
        "schema_version": 1,
        "encoding_id": "one_hot_v1",
        "status": "CANONICAL_VALIDATION_PENDING",
        "variable_count": len(one_hot.variables),
        "auxiliary_variable_count": 0,
        "instances": [
            {
                "instance": instance,
                "variables": [
                    {
                        "index": next(
                            variable.index
                            for variable in one_hot.variables
                            if variable.name == f"{instance}::{row['cell']}"
                        ),
                        "cell": row["cell"],
                        "option_index": int(row["option_index"]),
                    }
                    for row in rows
                ],
            }
            for instance, rows in ordered.items()
        ],
        "sources_sha256": {
            "objective": sha256(OBJECTIVE),
            "coefficients": sha256(COEFFICIENTS),
            "encoder": sha256(ENCODER),
        },
    }
    compact_registry_instances = []
    variable_cursor = 0
    for instance, rows in ordered.items():
        bit_count = 1 if len(rows) == 2 else 2
        codes = [
            {"option_index": index, "cell": row["cell"], "bits": [index]}
            if bit_count == 1
            else {
                "option_index": index,
                "cell": row["cell"],
                "bits": [index & 1, (index >> 1) & 1],
            }
            for index, row in enumerate(rows)
        ]
        compact_registry_instances.append(
            {
                "instance": instance,
                "variable_indices": list(range(variable_cursor, variable_cursor + bit_count)),
                "codes": codes,
                "invalid_codes": [] if bit_count == 1 else [[1, 1]],
            }
        )
        variable_cursor += bit_count
    compact_registry = {
        "schema_version": 1,
        "encoding_id": "compact_v1",
        "status": "CANONICAL_VALIDATION_PENDING",
        "variable_count": len(compact.variables),
        "auxiliary_variable_count": 0,
        "bit_order_within_instance": "least-significant code bit first",
        "instances": compact_registry_instances,
        "sources_sha256": {
            "objective": sha256(OBJECTIVE),
            "coefficients": sha256(COEFFICIENTS),
            "encoder": sha256(ENCODER),
        },
    }
    (PKG / "qubo/one_hot_v1/registry.json").write_text(
        json.dumps(one_hot_registry, indent=2, sort_keys=True) + "\n"
    )
    (PKG / "qubo/compact_v1/registry.json").write_text(
        json.dumps(compact_registry, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
