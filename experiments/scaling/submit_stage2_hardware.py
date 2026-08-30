"""Submit the approved Stage 2 full-grid hardware jobs without waiting for results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml
from qiskit import qpy
from qiskit_ibm_runtime import SamplerV2

from qaoa_circuit_bench.qaoa.adapters.qiskit.runtime import (
    load_ibm_backend,
    prepare_hardware_circuit,
)
from qaoa_circuit_bench.schema.ising import IsingArtifact
from qaoa_circuit_bench.utils.canonical_json import canonical_dumps

ROOT = Path(__file__).resolve().parents[2]
PREVIEW = ROOT / "artifacts/stage2_compact_scaling_preview_v1"
PROTOCOL = ROOT / "protocols/stage2_hardware_execution_v1.yaml"
OUTPUT = ROOT / "artifacts/stage2_compact_scaling_hardware_v1"


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_dumps(value))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-hardware", action="store_true")
    args = parser.parse_args()
    if not args.confirm_hardware:
        raise SystemExit("dry-run only; pass --confirm-hardware after preview review")

    protocol = yaml.safe_load(PROTOCOL.read_text())
    preview = json.loads((PREVIEW / "report.json").read_text())
    if protocol["status"] != "AUTHORIZED" or not protocol["explicit_user_approval"]:
        raise ValueError("Stage 2 hardware execution is not authorized")
    if preview["status"] != "PASS_SIMULATOR_AND_TRANSPILATION_PREVIEW":
        raise ValueError("Stage 2 preview did not pass")
    backend = load_ibm_backend(protocol["backend"])
    if not backend.status().operational:
        raise ValueError(f"backend {backend.name} is not operational")

    prepared_by_scale = {}
    preflight_cases = []
    for case in preview["cases"]:
        scale = int(case["compact_qubits"])
        ising = IsingArtifact.model_validate(
            json.loads((PREVIEW / f"{scale:03d}q/ising.json").read_text())
        )
        prepared = prepare_hardware_circuit(
            ising,
            int(protocol["depth_p"]),
            case["calibration"]["primary_parameters"],
            backend,
            optimization_level=int(protocol["optimization_level"]),
            transpiler_seed=int(protocol["seed_transpiler"]),
        )
        metadata = prepared.metadata.model_dump(mode="json")
        reviewed = case["transpilation"]
        for field in ("transpiled_depth", "two_qubit_gate_count"):
            if metadata[field] != reviewed[field]:
                raise ValueError(
                    f"{scale}Q refreshed {field}={metadata[field]} differs from reviewed "
                    f"preview {reviewed[field]}"
                )
        circuit_path = OUTPUT / f"{scale:03d}q/submitted_circuit.qpy"
        circuit_path.parent.mkdir(parents=True, exist_ok=True)
        with circuit_path.open("wb") as stream:
            qpy.dump(prepared.circuit, stream)
        prepared_by_scale[scale] = prepared
        preflight_cases.append({"compact_qubits": scale, "transpilation": metadata})
    write_json(
        OUTPUT / "submission_preflight.json",
        {
            "status": "PASS",
            "backend": backend.name,
            "qpu_jobs_submitted": 0,
            "cases": preflight_cases,
        },
    )

    checkpoint_path = OUTPUT / "submissions.json"
    checkpoint = (
        json.loads(checkpoint_path.read_text())
        if checkpoint_path.exists()
        else {
            "status": "SUBMITTING",
            "backend": backend.name,
            "shots_per_job": int(protocol["shots_per_job"]),
            "repeats_per_scale": int(protocol["repeats_per_scale"]),
            "submissions": [],
        }
    )
    existing = {
        (int(item["compact_qubits"]), int(item["repeat"])) for item in checkpoint["submissions"]
    }
    sampler = SamplerV2(mode=backend)
    for scale in protocol["scales"]:
        for repeat in range(1, int(protocol["repeats_per_scale"]) + 1):
            if (int(scale), repeat) in existing:
                continue
            job = sampler.run(
                [prepared_by_scale[int(scale)].circuit],
                shots=int(protocol["shots_per_job"]),
            )
            checkpoint["submissions"].append(
                {
                    "compact_qubits": int(scale),
                    "repeat": repeat,
                    "job_id": job.job_id(),
                }
            )
            write_json(checkpoint_path, checkpoint)
            print(scale, repeat, job.job_id(), flush=True)
    checkpoint["status"] = "SUBMITTED"
    checkpoint["qpu_jobs_submitted"] = len(checkpoint["submissions"])
    write_json(checkpoint_path, checkpoint)
    print(f"SUBMITTED {checkpoint['qpu_jobs_submitted']} jobs")


if __name__ == "__main__":
    main()
