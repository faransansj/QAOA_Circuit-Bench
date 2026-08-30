"""Validate evaluator, one-hot, and compact energy parity."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import random
from pathlib import Path

from qaoa_circuit_bench.path_b_evaluator import evaluate_sizing_assignment
from qaoa_circuit_bench.schema.ising import IsingArtifact
from qaoa_circuit_bench.schema.qubo import QuboArtifact

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"
OBJECTIVE = PKG / "objective/objective_v1.json"
COEFFICIENTS = PKG / "objective/option_coefficients.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def one_hot_bits(assignment: tuple[int, ...], registry: dict[str, object]) -> tuple[int, ...]:
    bits = [0] * int(registry["variable_count"])
    for choice, instance in zip(assignment, registry["instances"], strict=True):
        variables = instance["variables"]
        bits[int(variables[choice]["index"])] = 1
    return tuple(bits)


def compact_bits(assignment: tuple[int, ...], registry: dict[str, object]) -> tuple[int, ...]:
    bits = [0] * int(registry["variable_count"])
    for choice, instance in zip(assignment, registry["instances"], strict=True):
        code = instance["codes"][choice]["bits"]
        for index, bit in zip(instance["variable_indices"], code, strict=True):
            bits[int(index)] = int(bit)
    return tuple(bits)


def main() -> None:  # noqa: C901 - one linear audit trail is easier to inspect
    one_hot_registry_path = PKG / "qubo/one_hot_v1/registry.json"
    compact_registry_path = PKG / "qubo/compact_v1/registry.json"
    one_hot_qubo_path = PKG / "qubo/one_hot_v1/qubo.json"
    compact_qubo_path = PKG / "qubo/compact_v1/qubo.json"
    one_hot_ising_path = PKG / "ising/one_hot_v1/ising.json"
    compact_ising_path = PKG / "ising/compact_v1/ising.json"
    one_hot_registry = json.loads(one_hot_registry_path.read_text())
    compact_registry = json.loads(compact_registry_path.read_text())
    one_hot = QuboArtifact.from_json(one_hot_qubo_path)
    compact = QuboArtifact.from_json(compact_qubo_path)
    one_hot_ising = IsingArtifact.model_validate(json.loads(one_hot_ising_path.read_text()))
    compact_ising = IsingArtifact.model_validate(json.loads(compact_ising_path.read_text()))
    option_counts = tuple(len(instance["variables"]) for instance in one_hot_registry["instances"])
    baseline = tuple(0 for _ in option_counts)

    assignments = {baseline, tuple(count - 1 for count in option_counts)}
    for instance_index, count in enumerate(option_counts):
        for option in range(count):
            assignment = list(baseline)
            assignment[instance_index] = option
            assignments.add(tuple(assignment))
    rng = random.Random(0)
    for _ in range(512):
        assignments.add(tuple(rng.randrange(count) for count in option_counts))

    maximum_error = 0.0
    maximum_ising_error = 0.0
    for assignment in sorted(assignments):
        expected = evaluate_sizing_assignment(
            assignment, objective_path=OBJECTIVE, coefficients_path=COEFFICIENTS
        ).physical_objective
        one_hot_energy = one_hot.energy(one_hot_bits(assignment, one_hot_registry))
        compact_energy = compact.energy(compact_bits(assignment, compact_registry))
        one_hot_binary = one_hot_bits(assignment, one_hot_registry)
        compact_binary = compact_bits(assignment, compact_registry)
        maximum_error = max(
            maximum_error,
            abs(expected - one_hot_energy),
            abs(expected - compact_energy),
        )
        maximum_ising_error = max(
            maximum_ising_error,
            abs(
                one_hot_energy - one_hot_ising.energy(tuple(1 - 2 * bit for bit in one_hot_binary))
            ),
            abs(
                compact_energy - compact_ising.energy(tuple(1 - 2 * bit for bit in compact_binary))
            ),
        )
    if maximum_error > 1e-9:
        raise ValueError(f"energy parity failed: {maximum_error}")
    if maximum_ising_error > 1e-9:
        raise ValueError(f"QUBO/Ising parity failed: {maximum_ising_error}")

    two_option = [index for index, count in enumerate(option_counts) if count == 2][:3]
    three_option = [index for index, count in enumerate(option_counts) if count == 3][:3]
    extracted_indices = tuple(sorted(two_option + three_option))
    extracted_assignments = []
    for choices in itertools.product(*(range(option_counts[index]) for index in extracted_indices)):
        assignment = list(baseline)
        for index, choice in zip(extracted_indices, choices, strict=True):
            assignment[index] = choice
        extracted_assignments.append(tuple(assignment))
    energies = {
        assignment: evaluate_sizing_assignment(
            assignment, objective_path=OBJECTIVE, coefficients_path=COEFFICIENTS
        ).physical_objective
        for assignment in extracted_assignments
    }
    optimum = min(energies.values())
    evaluator_argmin = {key for key, value in energies.items() if math.isclose(value, optimum)}
    one_hot_argmin = {
        assignment
        for assignment in extracted_assignments
        if math.isclose(one_hot.energy(one_hot_bits(assignment, one_hot_registry)), optimum)
    }
    compact_argmin = {
        assignment
        for assignment in extracted_assignments
        if math.isclose(compact.energy(compact_bits(assignment, compact_registry)), optimum)
    }
    if evaluator_argmin != one_hot_argmin or evaluator_argmin != compact_argmin:
        raise ValueError("extracted exact argmin parity failed")

    one_hot_invalid_checks = 0
    one_hot_invalid_above_local_legal = True
    baseline_one_hot = list(one_hot_bits(baseline, one_hot_registry))
    for instance_position, instance in enumerate(one_hot_registry["instances"]):
        indices = [int(variable["index"]) for variable in instance["variables"]]
        local_legal = []
        for option in range(option_counts[instance_position]):
            assignment = list(baseline)
            assignment[instance_position] = option
            local_legal.append(one_hot.energy(one_hot_bits(tuple(assignment), one_hot_registry)))
        for state in itertools.product((0, 1), repeat=len(indices)):
            if sum(state) == 1:
                continue
            invalid = baseline_one_hot.copy()
            for index, bit in zip(indices, state, strict=True):
                invalid[index] = bit
            one_hot_invalid_above_local_legal &= one_hot.energy(tuple(invalid)) > min(local_legal)
            one_hot_invalid_checks += 1
    if not one_hot_invalid_above_local_legal:
        raise ValueError("one-hot exactly-one penalty failed")

    invalid_checks = 0
    invalid_above_local_legal = True
    baseline_compact = list(compact_bits(baseline, compact_registry))
    for instance in compact_registry["instances"]:
        if not instance["invalid_codes"]:
            continue
        invalid = baseline_compact.copy()
        for index, bit in zip(
            instance["variable_indices"], instance["invalid_codes"][0], strict=True
        ):
            invalid[int(index)] = int(bit)
        invalid_energy = compact.energy(tuple(invalid))
        local_legal = []
        instance_position = compact_registry["instances"].index(instance)
        for option in range(option_counts[instance_position]):
            assignment = list(baseline)
            assignment[instance_position] = option
            local_legal.append(compact.energy(compact_bits(tuple(assignment), compact_registry)))
        invalid_above_local_legal &= invalid_energy > min(local_legal)
        invalid_checks += 1
    if not invalid_above_local_legal:
        raise ValueError("compact invalid-state penalty failed")

    report = {
        "schema_version": 1,
        "status": "PASS",
        "legal_energy_parity": {
            "assignment_count": len(assignments),
            "coverage": (
                "baseline, all-max, every single-instance option, "
                "fixed-seed random full assignments"
            ),
            "maximum_absolute_error": maximum_error,
            "tolerance": 1e-9,
        },
        "qubo_ising_parity": {
            "maximum_absolute_error": maximum_ising_error,
            "tolerance": 1e-9,
            "offset_preserved": True,
        },
        "extracted_exact_parity": {
            "active_instance_indices": list(extracted_indices),
            "assignment_count": len(extracted_assignments),
            "argmin_count": len(evaluator_argmin),
            "argmin_sets_equal": True,
        },
        "one_hot_invalid_states": {
            "checked_states": one_hot_invalid_checks,
            "invalid_energy_above_local_legal_minimum": True,
        },
        "compact_invalid_states": {
            "checked_instances": invalid_checks,
            "invalid_energy_above_local_legal_minimum": True,
        },
        "canonical_counts": {"one_hot": len(one_hot.variables), "compact": len(compact.variables)},
        "sources_sha256": {
            "objective": sha256(OBJECTIVE),
            "coefficients": sha256(COEFFICIENTS),
            "one_hot_registry": sha256(one_hot_registry_path),
            "one_hot_qubo": sha256(one_hot_qubo_path),
            "compact_registry": sha256(compact_registry_path),
            "compact_qubo": sha256(compact_qubo_path),
            "one_hot_ising": sha256(one_hot_ising_path),
            "compact_ising": sha256(compact_ising_path),
        },
    }
    (PKG / "validation/encoding_parity_v1.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
