"""Exact factorized Stage 1 calibration for disconnected sizing encodings."""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

import numpy as np
from scipy.optimize import minimize

from qaoa_circuit_bench.qaoa.adapters.qiskit.circuit import statevector_probability_array
from qaoa_circuit_bench.schema.qubo import (
    QuadraticTerm,
    QuboArtifact,
    QuboMetadata,
    QuboVariable,
)


@dataclass(frozen=True)
class Component:
    indices: tuple[int, ...]
    legal_patterns: tuple[tuple[int, ...], ...]
    qubo: QuboArtifact


def restrict_qubo(
    qubo: QuboArtifact, active_indices: Sequence[int], fixed_bits: Sequence[int]
) -> QuboArtifact:
    """Fix inactive variables while preserving every offset contribution."""
    active = tuple(active_indices)
    active_set = set(active)
    if len(fixed_bits) != len(qubo.variables):
        raise ValueError("fixed_bits must cover the full QUBO")
    remap = {old: new for new, old in enumerate(active)}
    offset = qubo.offset
    linear = {
        str(remap[index]): value
        for index, value in map(_linear_item, qubo.linear.items())
        if index in active_set
    }
    quadratic: list[QuadraticTerm] = []
    for term in qubo.quadratic:
        i_active, j_active = term.i in active_set, term.j in active_set
        if i_active and j_active:
            quadratic.append(QuadraticTerm(i=remap[term.i], j=remap[term.j], value=term.value))
        elif i_active:
            key = str(remap[term.i])
            linear[key] = linear.get(key, 0.0) + term.value * fixed_bits[term.j]
        elif j_active:
            key = str(remap[term.j])
            linear[key] = linear.get(key, 0.0) + term.value * fixed_bits[term.i]
        else:
            offset += term.value * fixed_bits[term.i] * fixed_bits[term.j]
    for raw_index, value in qubo.linear.items():
        index = int(raw_index)
        if index not in active_set:
            offset += value * fixed_bits[index]
    return QuboArtifact(
        problem_id=qubo.problem_id,
        formulation_id=f"{qubo.formulation_id}_restricted",
        variables=[
            QuboVariable(index=new, name=qubo.variables[old].name, role=qubo.variables[old].role)
            for new, old in enumerate(active)
        ],
        linear={key: value for key, value in linear.items() if value != 0.0},
        quadratic=quadratic,
        offset=offset,
        metadata=QuboMetadata(
            num_design_variables=len(active),
            num_auxiliary_variables=0,
            num_total_variables=len(active),
            penalty=qubo.metadata.penalty,
            penalty_strategy=qubo.metadata.penalty_strategy,
            objective_range=qubo.metadata.objective_range,
            safety_factor=qubo.metadata.safety_factor,
            scaling_factor=qubo.metadata.scaling_factor,
        ),
    )


def _linear_item(item: tuple[str, float]) -> tuple[int, float]:
    return int(item[0]), item[1]


def make_components(
    qubo: QuboArtifact,
    instance_indices: Sequence[Sequence[int]],
    legal_patterns: Sequence[Sequence[Sequence[int]]],
) -> tuple[Component, ...]:
    components = []
    covered_pairs: set[tuple[int, int]] = set()
    for indices, patterns in zip(instance_indices, legal_patterns, strict=True):
        local_map = {global_index: local for local, global_index in enumerate(indices)}
        local_quadratic = [
            QuadraticTerm(i=local_map[t.i], j=local_map[t.j], value=t.value)
            for t in qubo.quadratic
            if t.i in local_map and t.j in local_map
        ]
        covered_pairs.update(
            (t.i, t.j) for t in qubo.quadratic if t.i in local_map and t.j in local_map
        )
        local = QuboArtifact(
            problem_id=qubo.problem_id,
            formulation_id=f"{qubo.formulation_id}_component",
            variables=[
                QuboVariable(index=i, name=qubo.variables[index].name)
                for i, index in enumerate(indices)
            ],
            linear={str(i): qubo.linear.get(str(index), 0.0) for i, index in enumerate(indices)},
            quadratic=local_quadratic,
            offset=0.0,
            metadata=QuboMetadata(
                num_design_variables=len(indices),
                num_auxiliary_variables=0,
                num_total_variables=len(indices),
                penalty=qubo.metadata.penalty,
            ),
        )
        components.append(
            Component(
                indices=tuple(indices),
                legal_patterns=tuple(tuple(pattern) for pattern in patterns),
                qubo=local,
            )
        )
    if covered_pairs != {(term.i, term.j) for term in qubo.quadratic}:
        raise ValueError("factorized calibration requires no cross-instance QUBO terms")
    return tuple(components)


def calibrate_factorized(
    qubo: QuboArtifact,
    components: Sequence[Component],
    initial_points: Sequence[Sequence[float]],
    *,
    max_iterations: int,
    enumerate_legal_assignments: bool = True,
) -> dict[str, object]:
    local_energies = [_dense_energies(component.qubo) for component in components]
    local_isings = [component.qubo.to_ising() for component in components]

    def objective(raw: np.ndarray) -> float:
        parameters = tuple(float(value) for value in raw)
        return qubo.offset + sum(
            float(np.dot(statevector_probability_array(ising, 1, parameters), energies))
            for ising, energies in zip(local_isings, local_energies, strict=True)
        )

    restarts: list[dict[str, object]] = []
    restart_expectations: list[float] = []
    for initial in initial_points:
        result = minimize(
            objective,
            np.asarray(initial, dtype=float),
            method="COBYLA",
            options={"maxiter": max_iterations},
        )
        restart_expectations.append(float(result.fun))
        restarts.append(
            {
                "initial_parameters": [float(value) for value in initial],
                "optimal_parameters": [float(value) for value in result.x],
                "ideal_expectation": float(result.fun),
                "evaluations": int(result.nfev),
                "optimizer_success": bool(result.success),
            }
        )
    primary = restarts[int(np.argmin(restart_expectations))]
    parameters = tuple(float(value) for value in cast(list[float], primary["optimal_parameters"]))
    probabilities = [statevector_probability_array(ising, 1, parameters) for ising in local_isings]
    tolerance = 1e-10
    local_legal = []
    modal_bits = [0] * len(qubo.variables)
    modal_probability = 1.0
    modal_energy = qubo.offset
    exact_min = qubo.offset
    legal_max = qubo.offset
    feasible_probability = 1.0
    exact_optimum_hit_probability = 1.0
    for component, local_probability in zip(components, probabilities, strict=True):
        states = []
        for pattern in component.legal_patterns:
            basis = sum(bit << position for position, bit in enumerate(pattern))
            states.append(
                (component.qubo.energy(pattern), float(local_probability[basis]), pattern)
            )
        local_legal.append(states)
        local_min = min(energy for energy, _, _ in states)
        exact_min += local_min
        legal_max += max(energy for energy, _, _ in states)
        feasible_probability *= sum(probability for _, probability, _ in states)
        exact_optimum_hit_probability *= sum(
            probability for energy, probability, _ in states if energy <= local_min + tolerance
        )
        best_energy, best_probability, best_pattern = max(states, key=lambda item: item[1])
        modal_energy += best_energy
        modal_probability *= best_probability
        for index, bit in zip(component.indices, best_pattern, strict=True):
            modal_bits[index] = bit
    threshold = exact_min + 0.01 * (legal_max - exact_min)
    near_optimum_hit_probability = None
    if enumerate_legal_assignments:
        near_optimum_hit_probability = 0.0
        for combination in itertools.product(*local_legal):
            energy = qubo.offset + sum(state[0] for state in combination)
            if energy <= threshold + tolerance:
                near_optimum_hit_probability += math.prod(state[1] for state in combination)
    return {
        "restarts": restarts,
        "primary_parameters": list(parameters),
        "ideal_expectation": cast(float, primary["ideal_expectation"]),
        "exact_legal_minimum": exact_min,
        "exact_legal_maximum": legal_max,
        "near_optimum_threshold": threshold,
        "feasible_probability": feasible_probability,
        "exact_optimum_hit_probability": exact_optimum_hit_probability,
        "near_optimum_hit_probability": near_optimum_hit_probability,
        "modal_legal_bitstring": list(modal_bits),
        "modal_legal_probability": modal_probability,
        "modal_legal_energy": modal_energy,
        "legal_assignment_count": math.prod(
            len(component.legal_patterns) for component in components
        ),
    }


def _dense_energies(qubo: QuboArtifact) -> np.ndarray:
    return np.asarray(
        [
            qubo.energy(tuple((basis >> index) & 1 for index in range(len(qubo.variables))))
            for basis in range(1 << len(qubo.variables))
        ],
        dtype=float,
    )
