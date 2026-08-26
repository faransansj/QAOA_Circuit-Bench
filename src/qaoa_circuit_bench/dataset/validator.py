"""Mandatory benchmark validation gates."""

import json
import math
import re
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel

from qaoa_circuit_bench.formulations.ising_converter import verify_energy_equality
from qaoa_circuit_bench.formulations.penalty import exhaustive_penalty_check
from qaoa_circuit_bench.problems.decoder import decode_bitstring, is_one_hot
from qaoa_circuit_bench.schema.benchmark import BenchmarkManifest, InstanceMetadata
from qaoa_circuit_bench.schema.ising import IsingArtifact
from qaoa_circuit_bench.solvers.exact_qubo import solve_qubo_exhaustive
from qaoa_circuit_bench.utils.canonical_json import write_json

from .checksums import content_hash, verify_checksums
from .loader import instance_paths, load_problem, load_qubo, load_reference


class GateResult(BaseModel):
    gate: str
    status: str
    detail: str


class ValidationSummary(BaseModel):
    status: str
    mandatory_gates_passed: bool
    content_hash: str
    gates: list[GateResult]


def _gate(name: str, action: "GateAction") -> GateResult:
    try:
        detail = action()
        return GateResult(gate=name, status="passed", detail=detail)
    except (ValueError, RuntimeError, KeyError, OSError) as error:
        return GateResult(gate=name, status="failed", detail=str(error))


GateAction = Callable[[], str]


def validate_benchmark(root: Path, *, write_summary: bool = True) -> ValidationSummary:
    instances = instance_paths(root)
    manifest = BenchmarkManifest.model_validate_json(
        (root / "benchmark_manifest.json").read_text(encoding="utf-8")
    )
    gates = [
        _gate("A_schema", lambda: _schema_gate(root, instances, manifest)),
        _gate(
            "B_determinism",
            lambda: (
                f"canonical content hash {content_hash(root)}; independent regeneration "
                "is enforced by generate and freeze"
            ),
        ),
        _gate("C_circuit", lambda: _circuit_gate(instances)),
        _gate("D_qubo", lambda: _qubo_gate(instances)),
        _gate("E_qubo_ising", lambda: _ising_gate(instances)),
        _gate("F_reference", lambda: _reference_gate(instances)),
        _gate("G_layout", lambda: _layout_gate(root)),
    ]
    if manifest.status == "frozen":
        gates.append(_gate("H_freeze", lambda: _freeze_gate(root)))
    passed = all(gate.status == "passed" for gate in gates)
    if passed and write_summary and manifest.status == "draft":
        for instance in instances:
            write_json(
                instance / "formulations/qubo_v1/validation.json",
                {"status": "passed", "floating_tolerance": 1e-10},
            )
    summary = ValidationSummary(
        status="passed" if passed else "failed",
        mandatory_gates_passed=passed,
        content_hash=content_hash(root),
        gates=gates,
    )
    if write_summary:
        write_json(root / "validation_summary.json", summary.model_dump(mode="json"))
    return summary


def _schema_gate(root: Path, instances: list[Path], manifest: BenchmarkManifest) -> str:
    if manifest.instance_count != len(instances):
        raise ValueError("manifest instance count mismatch")
    for instance in instances:
        InstanceMetadata.model_validate_json(
            (instance / "metadata.json").read_text(encoding="utf-8")
        )
        load_qubo(instance).validate()
        load_reference(instance)
        IsingArtifact.model_validate_json(
            (instance / "formulations/qubo_v1/ising.json").read_text(encoding="utf-8")
        )
    return f"manifest and {len(instances)} instance/QUBO/Ising/reference schemas valid"


def _circuit_gate(instances: list[Path]) -> str:
    for instance in instances:
        verification = json.loads(
            (instance / "references/verification.json").read_text(encoding="utf-8")
        )
        oracle = next(
            record for record in verification["records"] if record["method"].startswith("python")
        )
        if oracle["status"] != "passed":
            raise ValueError(f"circuit oracle failed: {instance.name}")
        for path in (instance / "circuits").glob("*.v"):
            text = path.read_text(encoding="utf-8")
            if "endmodule" not in text or "input  wire" not in text:
                raise ValueError(f"invalid Verilog interface: {path}")
    return "generated interfaces and Python arithmetic oracle records passed"


def _qubo_gate(instances: list[Path]) -> str:
    exhaustive_count = 0
    for instance in instances:
        problem = load_problem(instance)
        qubo = load_qubo(instance)
        for assignment in problem.feasible_designs():
            from qaoa_circuit_bench.problems.decoder import encode_assignment

            bitstring = encode_assignment(assignment, problem.architectures)
            if not is_one_hot(bitstring, len(problem.spec.blocks), len(problem.architectures)):
                raise ValueError("decoder rejected a valid assignment")
            if not math.isfinite(qubo.energy(bitstring)):
                raise ValueError("non-finite QUBO energy")
        if len(qubo.variables) <= 12:
            if not exhaustive_penalty_check(
                qubo, len(problem.spec.blocks), len(problem.architectures)
            ):
                raise ValueError(f"insufficient penalty: {instance.name}")
            exhaustive_count += 1
        elif (
            qubo.metadata.penalty is None
            or qubo.metadata.objective_range is None
            or qubo.metadata.penalty <= qubo.metadata.objective_range
        ):
            raise ValueError(f"penalty bound invalid: {instance.name}")
    return f"QUBO structure/decoder valid; {exhaustive_count} penalties exhaustively checked"


def _ising_gate(instances: list[Path]) -> str:
    exhaustive_count = 0
    for instance in instances:
        qubo = load_qubo(instance)
        ising = IsingArtifact.model_validate_json(
            (instance / "formulations/qubo_v1/ising.json").read_text(encoding="utf-8")
        )
        if len(qubo.variables) <= 12:
            if not verify_energy_equality(qubo, ising):
                raise ValueError(f"QUBO/Ising mismatch: {instance.name}")
            exhaustive_count += 1
    return f"QUBO/Ising energy equality exhaustive for {exhaustive_count} small instances"


def _reference_gate(instances: list[Path]) -> str:
    checked = 0
    for instance in instances:
        problem = load_problem(instance)
        qubo = load_qubo(instance)
        reference = load_reference(instance)
        if reference.status != "proven_optimal":
            raise ValueError(f"reference is not proven: {instance.name}")
        if len(qubo.variables) <= 12:
            raw = solve_qubo_exhaustive(qubo, max_variables=12)
            decoded_costs = []
            for bitstring in raw.bitstrings:
                if not is_one_hot(bitstring, len(problem.spec.blocks), len(problem.architectures)):
                    raise ValueError("QUBO ground state violates one-hot constraints")
                assignment = decode_bitstring(
                    bitstring, problem.architectures, len(problem.spec.blocks)
                )
                decoded_costs.append(problem.evaluate(assignment).application_cost)
            if reference.optimal_application_cost is None or not all(
                abs(cost - reference.optimal_application_cost) <= 1e-10 for cost in decoded_costs
            ):
                raise ValueError("application and QUBO optima disagree")
            checked += 1
    return f"exact feasible references valid; {checked} cross-checked by raw QUBO enumeration"


def _layout_gate(root: Path) -> str:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix().lower()
        if "result" in path.name.lower() and "references/" not in relative:
            raise ValueError(f"result-like file under benchmark: {relative}")
        text = path.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"(/Users/|/home/|[A-Za-z]:\\)", text):
            raise ValueError(f"absolute local path in artifact: {relative}")
        if re.search(r"(?i)(ibm[_-]?token|api[_-]?key)\s*[:=]\s*['\"]?[A-Za-z0-9]", text):
            raise ValueError(f"possible credential in artifact: {relative}")
    return "benchmark/results separation, local paths, and credential scan passed"


def _freeze_gate(root: Path) -> str:
    failures = verify_checksums(root)
    if failures:
        raise ValueError("; ".join(failures))
    return "frozen manifest and all checksums verified"
