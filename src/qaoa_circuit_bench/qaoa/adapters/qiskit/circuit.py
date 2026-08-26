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


def statevector_probabilities(
    ising: IsingArtifact, depth_p: int, parameters: Sequence[float]
) -> dict[str, float]:
    circuit = build_parameterized_circuit(ising, depth_p)
    ordered = []
    for layer in range(depth_p):
        gamma = next(item for item in circuit.parameters if item.name == f"gamma_{layer}")
        beta = next(item for item in circuit.parameters if item.name == f"beta_{layer}")
        ordered.extend([gamma, beta])
    bound = circuit.assign_parameters(dict(zip(ordered, parameters, strict=True)))
    probabilities = Statevector.from_instruction(bound).probabilities()
    size = len(ising.variable_ordering)
    return {
        f"{basis:0{size}b}"[::-1]: float(probability)
        for basis, probability in enumerate(np.asarray(probabilities))
        if probability > 1e-15
    }
