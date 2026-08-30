"""Run the frozen Stage 2 simulator and transpilation preview without QPU submission."""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from qaoa_circuit_bench.path_b_evaluator import evaluate_sizing_assignment
from qaoa_circuit_bench.qaoa.adapters.qiskit.runtime import (
    load_ibm_backend,
    prepare_hardware_circuit,
)
from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.stage1_encoding import (
    calibrate_factorized,
    make_components,
    restrict_qubo,
)
from qaoa_circuit_bench.utils.canonical_json import canonical_dumps

ROOT = Path(__file__).resolve().parents[2]
BENCHMARK = ROOT / "benchmarks/csla_nangate45_repro_v1"
PROTOCOL = ROOT / "protocols/main_compact_scaling_v1.yaml"
ACTIVE_SETS = ROOT / "protocols/stage2_active_sets_v1.json"
OBJECTIVE = BENCHMARK / "objective/objective_v1.json"
COEFFICIENTS = BENCHMARK / "objective/option_coefficients.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_dumps(value))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", default="artifacts/stage2_compact_scaling_preview_v1", type=Path
    )
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")

    manifest = json.loads((BENCHMARK / "manifest.json").read_text())
    active_sets = json.loads(ACTIVE_SETS.read_text())
    registry = json.loads((BENCHMARK / "qubo/compact_v1/registry.json").read_text())
    full_qubo = QuboArtifact.from_json(BENCHMARK / "qubo/compact_v1/qubo.json")
    reference = json.loads((BENCHMARK / "reference/reference_assignment.json").read_text())
    if manifest["status"] != "FROZEN":
        raise ValueError("Stage 2 requires a frozen benchmark")
    if active_sets["benchmark_digest"] != manifest["benchmark_digest"]:
        raise ValueError("Stage 2 active-set benchmark digest mismatch")

    records = {record["instance"]: record for record in registry["instances"]}
    instance_positions = {
        instance: position for position, instance in enumerate(reference["instance_order"])
    }
    reference_assignment = tuple(int(value) for value in reference["assignment_option_indices"])
    reference_evaluation = evaluate_sizing_assignment(
        reference_assignment, objective_path=OBJECTIVE, coefficients_path=COEFFICIENTS
    )
    rng = np.random.Generator(np.random.PCG64DXSM(0))
    initial_points = rng.uniform(0.0, np.pi, size=(8, 2)).tolist()
    backend = load_ibm_backend("ibm_pittsburgh")
    cases: list[dict[str, Any]] = []

    for scale in active_sets["scales"]:
        active_instances = list(scale["active_instances"])
        old_indices = [
            [int(index) for index in records[name]["variable_indices"]] for name in active_instances
        ]
        active_indices = [index for indices in old_indices for index in indices]
        restricted = restrict_qubo(full_qubo, active_indices, [0] * len(full_qubo.variables))
        remap = {old: new for new, old in enumerate(active_indices)}
        component_indices = [[remap[index] for index in indices] for indices in old_indices]
        patterns = [
            [[int(bit) for bit in code["bits"]] for code in records[name]["codes"]]
            for name in active_instances
        ]
        components = make_components(restricted, component_indices, patterns)
        calibration = calibrate_factorized(
            restricted,
            components,
            initial_points,
            max_iterations=40,
            enumerate_legal_assignments=False,
        )
        modal_bits = list(calibration["modal_legal_bitstring"])
        merged_assignment = list(reference_assignment)
        for name, indices in zip(active_instances, component_indices, strict=True):
            bits = [modal_bits[index] for index in indices]
            code = next(code for code in records[name]["codes"] if code["bits"] == bits)
            merged_assignment[instance_positions[name]] = int(code["option_index"])
        full_evaluation = evaluate_sizing_assignment(
            tuple(merged_assignment), objective_path=OBJECTIVE, coefficients_path=COEFFICIENTS
        )
        prepared = prepare_hardware_circuit(
            restricted.to_ising(),
            1,
            calibration["primary_parameters"],
            backend,
            optimization_level=1,
            transpiler_seed=0,
        )
        case = {
            "compact_qubits": len(restricted.variables),
            "active_instance_count": len(active_instances),
            "active_instances": active_instances,
            "calibration": calibration,
            "merged_assignment_option_indices": merged_assignment,
            "merged_full_evaluation": asdict(full_evaluation),
            "full_objective_improvement": (
                reference_evaluation.physical_objective - full_evaluation.physical_objective
            ),
            "transpilation": prepared.metadata.model_dump(mode="json"),
        }
        case_dir = output / f"{len(restricted.variables):03d}q"
        restricted.to_json(case_dir / "qubo.json")
        write_json(case_dir / "ising.json", restricted.to_ising().model_dump(mode="json"))
        write_json(case_dir / "result.json", case)
        cases.append(case)

    report = {
        "schema_version": 1,
        "status": "PASS_SIMULATOR_AND_TRANSPILATION_PREVIEW",
        "qpu_jobs_submitted": 0,
        "backend_substitution": None,
        "protocol": {
            "encoding": "compact_v1",
            "depth_p": 1,
            "optimizer": "COBYLA",
            "max_iterations_per_restart": 40,
            "restarts": 8,
            "initialization_seed": 0,
            "optimizer_seed": 0,
            "backend": "ibm_pittsburgh",
            "optimization_level": 1,
            "seed_transpiler": 0,
        },
        "reference_full_evaluation": asdict(reference_evaluation),
        "source_sha256": {
            "benchmark_manifest": sha256(BENCHMARK / "manifest.json"),
            "protocol": sha256(PROTOCOL),
            "active_sets": sha256(ACTIVE_SETS),
            "runner": sha256(Path(__file__)),
        },
        "initial_points": initial_points,
        "cases": cases,
    }
    write_json(output / "report.json", report)
    print(report["status"])


if __name__ == "__main__":
    main()
