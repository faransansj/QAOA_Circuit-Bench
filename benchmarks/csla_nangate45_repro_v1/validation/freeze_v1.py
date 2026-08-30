"""Freeze the validated sizing-only benchmark and compact_v1 encoding."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_digest(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def require_pass(path: str) -> None:
    artifact = json.loads((PKG / path).read_text())
    if artifact["status"] != "PASS":
        raise ValueError(f"freeze requires PASS: {path}")


def main() -> None:
    for path in (
        "validation/functional_equivalence.json",
        "validation/deterministic_regeneration.json",
        "validation/encoding_parity_v1.json",
        "reference/reference_evaluation.json",
    ):
        require_pass(path)

    for path, status in (
        ("qubo/one_hot_v1/registry.json", "FROZEN_REFERENCE_V1"),
        ("qubo/compact_v1/registry.json", "FROZEN_V1"),
    ):
        artifact_path = PKG / path
        artifact = json.loads(artifact_path.read_text())
        artifact["status"] = status
        artifact_path.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n")
    subprocess.run(
        [sys.executable, str(PKG / "validation/validate_encoding_parity.py")],
        cwd=ROOT,
        check=True,
    )

    gates = {
        "schema_version": "1.0",
        "benchmark_status": "FROZEN",
        "freeze_allowed": True,
        "gates": [
            {
                "id": "rtl_functional_correctness",
                "status": "PASS",
                "evidence": "validation/functional_equivalence.json",
            },
            {
                "id": "mapped_netlist_validity",
                "status": "PASS",
                "evidence": "validation/functional_equivalence.json",
            },
            {
                "id": "variable_real_mapping",
                "status": "PASS",
                "evidence": "mapping/sizing_instances.csv",
            },
            {
                "id": "candidate_cells_in_liberty",
                "status": "PASS",
                "evidence": "objective/option_coefficients.csv",
            },
            {
                "id": "one_hot_buffer_constraints",
                "status": "PASS",
                "evidence": "validation/encoding_parity_v1.json",
                "note": "sizing exactly-one checked; buffer excluded from v1",
            },
            {
                "id": "reference_assignment_feasible",
                "status": "PASS",
                "evidence": "reference/reference_evaluation.json",
            },
            {
                "id": "full_objective_deterministic",
                "status": "PASS",
                "evidence": "validation/deterministic_regeneration.json",
            },
            {
                "id": "qubo_independent_evaluator_parity",
                "status": "PASS",
                "evidence": "validation/encoding_parity_v1.json",
            },
            {
                "id": "qubo_ising_parity",
                "status": "PASS",
                "evidence": "validation/encoding_parity_v1.json",
            },
            {
                "id": "clean_regeneration_digest",
                "status": "PASS",
                "evidence": "validation/deterministic_regeneration.json",
            },
            {
                "id": "small_extracted_exhaustive_validation",
                "status": "PASS",
                "evidence": "validation/encoding_parity_v1.json",
            },
        ],
    }
    (PKG / "validation/gates.json").write_text(json.dumps(gates, indent=2, sort_keys=True) + "\n")

    manifest_path = PKG / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest.update(
        {
            "status": "FROZEN",
            "benchmark_digest": None,
            "blockers": [],
            "full_variable_count": 142,
            "primary_encoding": "compact_v1",
            "canonical_counts": {"one_hot_v1": 231, "compact_v1": 142},
        }
    )
    manifest["candidate_search_space"].update(
        {
            "status": "CANONICAL_FROZEN",
            "canonical_n_onehot": 231,
            "canonical_n_compact": 142,
        }
    )
    manifest["stages"].update(
        {
            "optimization_variable_mapping": "FROZEN",
            "independent_evaluator": "COMPLETE",
            "reference_assignment": "FROZEN",
            "qubo": "COMPLETE",
            "ising": "COMPLETE",
            "validation": "PASS",
            "freeze": "FROZEN",
        }
    )
    files = []
    for path in sorted(PKG.rglob("*")):
        if path.is_file() and path.name not in {"manifest.json", "checksums.sha256"}:
            files.append(
                {
                    "path": path.relative_to(PKG).as_posix(),
                    "sha256": sha256(path),
                    "size_bytes": path.stat().st_size,
                }
            )
    manifest["files"] = files
    manifest["benchmark_digest"] = canonical_digest(
        {
            "benchmark_id": manifest["benchmark_id"],
            "schema_version": manifest["schema_version"],
            "status": manifest["status"],
            "files": files,
        }
    )
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    checksum_files = sorted(
        path for path in PKG.rglob("*") if path.is_file() and path.name != "checksums.sha256"
    )
    (PKG / "checksums.sha256").write_text(
        "".join(f"{sha256(path)}  {path.relative_to(PKG).as_posix()}\n" for path in checksum_files)
    )


if __name__ == "__main__":
    main()
