"""Freeze nested compact-v1 active sets before Stage 2 results exist."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = ROOT / "benchmarks/csla_nangate45_repro_v1"
TARGETS = (6, 12, 24, 32, 36, 48, 80, 142)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    registry_path = BENCHMARK / "qubo/compact_v1/registry.json"
    manifest_path = BENCHMARK / "manifest.json"
    registry = json.loads(registry_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    remaining = sorted(registry["instances"], key=lambda item: item["instance"])
    selected: list[dict[str, object]] = []
    scales = []
    current_qubits = 0
    for target in TARGETS:
        while current_qubits < target:
            budget = target - current_qubits
            index = next(
                i for i, item in enumerate(remaining) if len(item["variable_indices"]) <= budget
            )
            item = remaining.pop(index)
            selected.append(item)
            current_qubits += len(item["variable_indices"])
        scales.append(
            {
                "compact_qubits": target,
                "active_instance_count": len(selected),
                "active_instances": sorted(str(item["instance"]) for item in selected),
            }
        )
    if remaining or current_qubits != registry["variable_count"]:
        raise ValueError("final Stage 2 active set must cover compact_v1 exactly")
    artifact = {
        "schema_version": 1,
        "status": "FROZEN_BEFORE_STAGE_2_RESULTS",
        "benchmark_digest": manifest["benchmark_digest"],
        "compact_registry_sha256": sha256(registry_path),
        "selection_policy": {
            "name": "nested_lexicographic_whole_instance_greedy",
            "description": (
                "At each target, scan unselected instances in lexicographic order and add "
                "the first whole instance whose compact bit count fits the remaining budget."
            ),
            "partial_instance_selection": False,
            "result_independent": True,
        },
        "scales": scales,
    }
    output = ROOT / "protocols/stage2_active_sets_v1.json"
    output.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
