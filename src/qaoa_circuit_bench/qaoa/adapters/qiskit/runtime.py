"""Thin IBM Runtime adapter: bind, transpile, submit, and return raw counts."""

from __future__ import annotations

import os
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from qiskit import QuantumCircuit
from qiskit.providers import BackendV2
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from qaoa_circuit_bench.qaoa.adapters.qiskit.circuit import (
    bind_qaoa_parameters,
    build_parameterized_circuit,
)
from qaoa_circuit_bench.schema.hardware import TranspilationMetadata
from qaoa_circuit_bench.schema.ising import IsingArtifact


@dataclass(frozen=True)
class PreparedHardwareCircuit:
    circuit: QuantumCircuit
    metadata: TranspilationMetadata


@dataclass(frozen=True)
class _CalibrationMetadata:
    timestamp: str | None = None
    mean_readout_error: float | None = None
    mean_two_qubit_gate_error: float | None = None


def _backend_name(backend: BackendV2) -> str:
    return str(backend.name)


def _calibration_metadata(backend: BackendV2, physical_qubits: list[int]) -> _CalibrationMetadata:
    try:
        properties = backend.properties()
        timestamp = properties.last_update_date.isoformat() if properties.last_update_date else None
        readout = [float(properties.readout_error(qubit)) for qubit in physical_qubits]
        two_qubit_errors = [
            float(parameter.value)
            for gate in properties.gates
            if len(gate.qubits) == 2 and all(qubit in physical_qubits for qubit in gate.qubits)
            for parameter in gate.parameters
            if parameter.name == "gate_error"
        ]
        return _CalibrationMetadata(
            timestamp=timestamp,
            mean_readout_error=sum(readout) / len(readout) if readout else None,
            mean_two_qubit_gate_error=(
                sum(two_qubit_errors) / len(two_qubit_errors) if two_qubit_errors else None
            ),
        )
    except Exception:  # backend calibration APIs are optional and provider-specific
        return _CalibrationMetadata()


def prepare_hardware_circuit(
    ising: IsingArtifact,
    depth_p: int,
    parameters: Sequence[float],
    backend: BackendV2,
    *,
    optimization_level: int,
    transpiler_seed: int,
) -> PreparedHardwareCircuit:
    logical_qubits = len(ising.variable_ordering)
    if backend.num_qubits < logical_qubits:
        raise ValueError(
            f"backend {_backend_name(backend)} has {backend.num_qubits} qubits; "
            f"{logical_qubits} required"
        )
    logical = build_parameterized_circuit(ising, depth_p)
    measured = bind_qaoa_parameters(logical, depth_p, parameters)
    measured.measure_all()
    pass_manager = generate_preset_pass_manager(
        backend=backend,
        optimization_level=optimization_level,
        seed_transpiler=transpiler_seed,
    )
    isa_circuit = pass_manager.run(measured)
    if isa_circuit.parameters:
        raise ValueError("transpiled hardware circuit still contains unbound parameters")
    layout = isa_circuit.layout
    if layout is None:
        raise ValueError("transpiler did not produce layout metadata")
    initial_layout = [
        int(layout.initial_layout[measured.qubits[index]]) for index in range(logical_qubits)
    ]
    physical_qubits = [int(value) for value in layout.final_index_layout()[:logical_qubits]]
    gate_counts = {str(name): int(count) for name, count in isa_circuit.count_ops().items()}
    two_qubit_gate_count = sum(
        1 for instruction in isa_circuit.data if len(instruction.qubits) == 2
    )
    calibration = _calibration_metadata(backend, physical_qubits)
    metadata = TranspilationMetadata(
        backend_name=_backend_name(backend),
        backend_num_qubits=int(backend.num_qubits),
        logical_qubits=logical_qubits,
        physical_qubits=physical_qubits,
        initial_layout=initial_layout,
        optimization_level=optimization_level,
        transpiler_seed=transpiler_seed,
        transpiled_depth=int(isa_circuit.depth()),
        transpiled_size=int(isa_circuit.size()),
        gate_counts=gate_counts,
        two_qubit_gate_count=two_qubit_gate_count,
        backend_calibration_timestamp=calibration.timestamp,
        mean_readout_error=calibration.mean_readout_error,
        mean_two_qubit_gate_error=calibration.mean_two_qubit_gate_error,
    )
    return PreparedHardwareCircuit(circuit=isa_circuit, metadata=metadata)


def _credential(name: str, env_path: Path | None = None) -> str | None:
    if value := os.getenv(name):
        return value
    env_path = env_path or Path(__file__).resolve().parents[5] / ".env"
    if not env_path.exists():
        return None
    for raw_line in env_path.read_text().splitlines():
        key, separator, value = raw_line.strip().removeprefix("export ").partition("=")
        if separator and key == name:
            return value.strip().strip("'\"") or None
    return None


def load_ibm_backend(name: str) -> BackendV2:
    from qiskit_ibm_runtime import QiskitRuntimeService

    token = _credential("QISKIT_IBM_TOKEN")
    instance = _credential("QISKIT_IBM_INSTANCE")
    service = (
        QiskitRuntimeService(channel="ibm_quantum_platform", token=token, instance=instance)
        if token
        else QiskitRuntimeService()
    )
    backend = cast(BackendV2, service.backend(name))
    if _backend_name(backend) != name:
        raise ValueError(f"requested backend {name!r}, Runtime returned {_backend_name(backend)!r}")
    return backend


def run_sampler(
    prepared: PreparedHardwareCircuit, backend: BackendV2, shots: int
) -> tuple[str, dict[str, int], float, float | None]:
    from qiskit_ibm_runtime import SamplerV2

    start = time.perf_counter()
    job = SamplerV2(mode=backend).run([prepared.circuit], shots=shots)
    result = job.result()
    wall_clock_seconds = time.perf_counter() - start
    counts = {str(key): int(value) for key, value in result[0].data.meas.get_counts().items()}
    try:
        metrics = job.metrics()
        usage = metrics.get("usage", {}) if isinstance(metrics, dict) else {}
        qpu_seconds = usage.get("seconds") if isinstance(usage, dict) else None
    except Exception:  # completed counts must survive unavailable optional job metrics
        qpu_seconds = None
    return (
        str(job.job_id()),
        counts,
        wall_clock_seconds,
        (float(qpu_seconds) if qpu_seconds is not None else None),
    )
