"""Run the frozen Stage 1 encoding calibration without QPU submission."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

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
ACTIVE_SETS = ROOT / "protocols/stage1_active_sets_v1.json"
PROTOCOL = ROOT / "protocols/encoding_development_v1.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_dumps(value))


def encoding_inputs(
    encoding: str, active_instances: list[str]
) -> tuple[QuboArtifact, list[list[int]], list[list[list[int]]]]:
    qubo = QuboArtifact.from_json(BENCHMARK / f"qubo/{encoding}/qubo.json")
    registry = json.loads((BENCHMARK / f"qubo/{encoding}/registry.json").read_text())
    records = {record["instance"]: record for record in registry["instances"]}
    full_fixed = [0] * len(qubo.variables)
    if encoding == "one_hot_v1":
        for record in registry["instances"]:
            full_fixed[int(record["variables"][0]["index"])] = 1
        old_indices = [
            [int(variable["index"]) for variable in records[name]["variables"]]
            for name in active_instances
        ]
        patterns = [
            [
                [int(position == option) for position in range(len(indices))]
                for option in range(len(indices))
            ]
            for indices in old_indices
        ]
    else:
        old_indices = [
            [int(index) for index in records[name]["variable_indices"]] for name in active_instances
        ]
        patterns = [
            [[int(bit) for bit in code["bits"]] for code in records[name]["codes"]]
            for name in active_instances
        ]
    active_indices = [index for indices in old_indices for index in indices]
    restricted = restrict_qubo(qubo, active_indices, full_fixed)
    remap = {old: new for new, old in enumerate(active_indices)}
    component_indices = [[remap[index] for index in indices] for indices in old_indices]
    return restricted, component_indices, patterns


def main() -> None:  # noqa: C901 - linear protocol execution is audit-friendly
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="artifacts/stage1_encoding_calibration_v1", type=Path)
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")
    manifest = json.loads((BENCHMARK / "manifest.json").read_text())
    active_sets = json.loads(ACTIVE_SETS.read_text())
    if manifest["status"] != "FROZEN":
        raise ValueError("Stage 1 requires a frozen benchmark")
    if active_sets["benchmark_digest"] != manifest["benchmark_digest"]:
        raise ValueError("active-set benchmark digest mismatch")

    rng = np.random.Generator(np.random.PCG64DXSM(0))
    initial_points = rng.uniform(0.0, np.pi, size=(8, 2)).tolist()
    cases: list[dict[str, Any]] = []
    restricted_artifacts: dict[tuple[str, str], QuboArtifact] = {}
    for scale in ("small", "medium", "large"):
        active_instances = list(active_sets["scales"][scale]["active_instances"])
        for encoding in ("one_hot_v1", "compact_v1"):
            qubo, indices, patterns = encoding_inputs(encoding, active_instances)
            components = make_components(qubo, indices, patterns)
            calibration = calibrate_factorized(qubo, components, initial_points, max_iterations=40)
            ising = qubo.to_ising()
            case_dir = output / scale / encoding
            qubo.to_json(case_dir / "qubo.json")
            write_json(case_dir / "ising.json", ising.model_dump(mode="json"))
            coefficients = [*qubo.linear.values(), *(term.value for term in qubo.quadratic)]
            case = {
                "scale": scale,
                "encoding": encoding,
                "active_instances": active_instances,
                "qubits": len(qubo.variables),
                "qubo_offset": qubo.offset,
                "qubo_coefficient_minimum": min(coefficients),
                "qubo_coefficient_maximum": max(coefficients),
                "qubo_coefficient_maximum_absolute": max(map(abs, coefficients)),
                "qubo_interaction_edge_count": len(qubo.quadratic),
                "calibration": calibration,
                "transpilation": None,
            }
            write_json(case_dir / "simulator_result.json", case)
            cases.append(case)
            restricted_artifacts[(scale, encoding)] = qubo

    backend_error = None
    try:
        backend = load_ibm_backend("ibm_pittsburgh")
    except Exception as error:  # provider/auth/network availability is external
        backend = None
        backend_error = {"type": type(error).__name__, "message": str(error)}
    if backend is not None:
        for case in cases:
            qubo = restricted_artifacts[(case["scale"], case["encoding"])]
            parameters = case["calibration"]["primary_parameters"]
            prepared = prepare_hardware_circuit(
                qubo.to_ising(),
                1,
                parameters,
                backend,
                optimization_level=1,
                transpiler_seed=0,
            )
            case["transpilation"] = prepared.metadata.model_dump(mode="json")
            write_json(
                output / case["scale"] / case["encoding"] / "transpilation.json",
                case["transpilation"],
            )

    status = "PASS" if backend is not None else "BLOCKED_TRANSPILATION_BACKEND_UNAVAILABLE"
    report = {
        "schema_version": 1,
        "status": status,
        "qpu_jobs_submitted": 0,
        "backend_substitution": None,
        "backend_error": backend_error,
        "protocol": {
            "depth_p": 1,
            "optimizer": "COBYLA",
            "max_iterations_per_restart": 40,
            "restarts": 8,
            "initialization_seed": 0,
            "optimizer_seed": 0,
            "same_initial_points_across_encodings": True,
            "optimize_each_encoding_independently": True,
            "near_optimum_fraction_of_legal_range": 0.01,
            "backend": "ibm_pittsburgh",
            "optimization_level": 1,
            "seed_transpiler": 0,
        },
        "source_sha256": {
            "benchmark_manifest": sha256(BENCHMARK / "manifest.json"),
            "active_sets": sha256(ACTIVE_SETS),
            "protocol": sha256(PROTOCOL),
            "runner": sha256(Path(__file__)),
        },
        "initial_points": initial_points,
        "cases": cases,
    }
    write_json(output / "report.json", report)
    print(status)


if __name__ == "__main__":
    main()
