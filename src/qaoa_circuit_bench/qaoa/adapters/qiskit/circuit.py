"""Qiskit adapter for QAOA circuit construction and ideal statevectors."""

from collections.abc import Sequence

import numpy as np
from qiskit.circuit import Parameter, QuantumCircuit
from qiskit.quantum_info import Statevector

from qaoa_circuit_bench.schema.ising import IsingArtifact


def build_parameterized_circuit(ising: IsingArtifact, depth_p: int) -> QuantumCircuit:
    size = len(ising.variable_ordering)
    circuit = QuantumCircuit(size)
    circuit.h(range(size))
    for layer in range(depth_p):
        gamma = Parameter(f"gamma_{layer}")
        beta = Parameter(f"beta_{layer}")
        for raw_index, coefficient in ising.h.items():
            circuit.rz(2.0 * coefficient * gamma, int(raw_index))
        for term in ising.j:
            circuit.cx(term.i, term.j)
            circuit.rz(2.0 * term.value * gamma, term.j)
            circuit.cx(term.i, term.j)
        circuit.rx(2.0 * beta, range(size))
    return circuit


def bind_qaoa_parameters(
    circuit: QuantumCircuit, depth_p: int, parameters: Sequence[float]
) -> QuantumCircuit:
    """Bind gamma_0, beta_0, gamma_1, beta_1, ... without SDK ordering drift."""
    if len(parameters) != 2 * depth_p:
        raise ValueError(f"expected {2 * depth_p} QAOA parameters, got {len(parameters)}")
    by_name = {parameter.name: parameter for parameter in circuit.parameters}
    ordered = [by_name[f"{kind}_{layer}"] for layer in range(depth_p) for kind in ("gamma", "beta")]
    return circuit.assign_parameters(dict(zip(ordered, parameters, strict=True)))


def statevector_probability_array(
    ising: IsingArtifact, depth_p: int, parameters: Sequence[float]
) -> np.ndarray:
    circuit = bind_qaoa_parameters(build_parameterized_circuit(ising, depth_p), depth_p, parameters)
    return np.asarray(Statevector.from_instruction(circuit).probabilities())


def statevector_probabilities(
    ising: IsingArtifact, depth_p: int, parameters: Sequence[float]
) -> dict[str, float]:
    probabilities = statevector_probability_array(ising, depth_p, parameters)
    size = len(ising.variable_ordering)
    return {
        f"{basis:0{size}b}"[::-1]: float(probability)
        for basis, probability in enumerate(np.asarray(probabilities))
        if probability > 1e-15
    }
