"""Seeded QAOA optimizer loop independent from Qiskit public types."""

import time
from collections import Counter

import numpy as np
from scipy.optimize import minimize

from qaoa_circuit_bench.problems.block_architecture_selection import (
    BlockArchitectureProblem,
)
from qaoa_circuit_bench.problems.decoder import decode_bitstring, is_one_hot
from qaoa_circuit_bench.qaoa.adapters.qiskit.circuit import (
    statevector_probabilities,
    statevector_probability_array,
)
from qaoa_circuit_bench.qaoa.config import QaoaConfig
from qaoa_circuit_bench.schema.ising import IsingArtifact
from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.schema.result import (
    ProbabilitySample,
    QaoaRunResult,
    SampleCount,
)


def expectation(qubo: QuboArtifact, probabilities: dict[str, float]) -> float:
    return float(
        sum(
            probability * qubo.energy(bitstring) for bitstring, probability in probabilities.items()
        )
    )


def _dense_qubo_energies(qubo: QuboArtifact) -> np.ndarray:
    basis = np.arange(1 << len(qubo.variables), dtype=np.uint64)
    energies = np.full(basis.size, qubo.offset, dtype=np.float64)
    for raw_index, coefficient in qubo.linear.items():
        energies += coefficient * ((basis >> int(raw_index)) & 1)
    for term in qubo.quadratic:
        energies += term.value * (((basis >> term.i) & 1) * ((basis >> term.j) & 1))
    return energies


def run_qaoa(
    problem: BlockArchitectureProblem,
    qubo: QuboArtifact,
    ising: IsingArtifact,
    config: QaoaConfig,
) -> QaoaRunResult:
    start = time.perf_counter()
    parameter_rng = np.random.Generator(
        np.random.PCG64DXSM(config.qaoa_parameter_initialization_seed)
    )
    shot_rng = np.random.Generator(np.random.PCG64DXSM(config.shot_sampling_seed))
    best_value = float("inf")
    best_parameters: list[float] = []
    evaluations = 0
    converged = False
    if not config.persist_probabilities and config.mode != "statevector":
        raise ValueError("probability persistence can only be disabled in statevector mode")
    dense_energies = _dense_qubo_energies(qubo) if not config.persist_probabilities else None

    def objective(parameters: np.ndarray) -> float:
        nonlocal evaluations
        bound_parameters = [float(value) for value in parameters]
        evaluations += 1
        if dense_energies is not None:
            probabilities_array = statevector_probability_array(
                ising, config.depth_p, bound_parameters
            )
            return float(np.dot(probabilities_array, dense_energies))
        probabilities = statevector_probabilities(ising, config.depth_p, bound_parameters)
        if config.mode == "statevector":
            return expectation(qubo, probabilities)
        bitstrings = list(probabilities)
        sampled = shot_rng.choice(
            bitstrings,
            size=config.shots,
            p=[probabilities[bitstring] for bitstring in bitstrings],
        )
        return float(np.mean([qubo.energy(str(bitstring)) for bitstring in sampled]))

    for _ in range(config.restarts):
        initial = parameter_rng.uniform(0.0, np.pi, size=2 * config.depth_p)
        result = minimize(
            objective,
            initial,
            method=config.optimizer,
            options={"maxiter": config.max_iterations},
        )
        value = float(result.fun)
        if value < best_value:
            best_value = value
            best_parameters = [float(value) for value in result.x]
            converged = bool(result.success)

    probabilities = (
        statevector_probabilities(ising, config.depth_p, best_parameters)
        if config.persist_probabilities
        else {}
    )
    samples: list[SampleCount] = []
    total_shots: int | None = None
    if config.mode == "shot":
        bitstrings = list(probabilities)
        sampled = shot_rng.choice(
            bitstrings,
            size=config.shots,
            p=[probabilities[bitstring] for bitstring in bitstrings],
        )
        samples = [
            SampleCount(bitstring=bitstring, count=count)
            for bitstring, count in sorted(Counter(map(str, sampled)).items())
        ]
        total_shots = (evaluations + 1) * config.shots

    feasible_costs = []
    for bitstring, probability in probabilities.items():
        if probability <= 1e-15 or not is_one_hot(
            bitstring, len(problem.spec.blocks), len(problem.architectures)
        ):
            continue
        assignment = decode_bitstring(bitstring, problem.architectures, len(problem.spec.blocks))
        feasible_costs.append(problem.evaluate(assignment).application_cost)

    return QaoaRunResult(
        problem_id=qubo.problem_id,
        formulation_id=qubo.formulation_id,
        engine="qiskit-statevector",
        mode=config.mode,
        depth_p=config.depth_p,
        num_parameters=2 * config.depth_p,
        optimizer=config.optimizer,
        optimizer_maxiter=config.max_iterations,
        num_optimizer_evaluations=evaluations,
        shots_per_evaluation=config.shots if config.mode == "shot" else None,
        total_shots=total_shots,
        num_restarts=config.restarts,
        wall_clock_seconds=time.perf_counter() - start,
        converged=converged,
        optimal_parameters=best_parameters,
        best_expectation=best_value,
        best_sampled_feasible_cost=min(feasible_costs) if feasible_costs else None,
        samples=samples,
        probabilities=[
            ProbabilitySample(bitstring=bitstring, probability=probability)
            for bitstring, probability in sorted(probabilities.items())
        ],
        seeds={
            "qaoa_parameter_initialization": config.qaoa_parameter_initialization_seed,
            "classical_optimizer": config.classical_optimizer_seed,
            "shot_sampling": config.shot_sampling_seed,
        },
    )
