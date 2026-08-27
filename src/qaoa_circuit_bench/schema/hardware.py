"""IBM QPU execution artifacts, separate from ideal simulator results."""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

HARDWARE_RESULT_SCHEMA_VERSION = "1.1"
HARDWARE_REPEAT_SCHEMA_VERSION = "1.0"


class TranspilationMetadata(BaseModel):
    backend_name: str
    backend_num_qubits: int = Field(ge=1)
    logical_qubits: int = Field(ge=1)
    physical_qubits: list[int]
    initial_layout: list[int]
    optimization_level: int = Field(ge=0, le=3)
    transpiler_seed: int
    transpiled_depth: int = Field(ge=0)
    transpiled_size: int = Field(ge=0)
    gate_counts: dict[str, int]
    two_qubit_gate_count: int = Field(ge=0)
    backend_calibration_timestamp: str | None = None
    mean_readout_error: float | None = None
    mean_two_qubit_gate_error: float | None = None


class MetricSummary(BaseModel):
    values: list[float] = Field(min_length=1)
    mean: float
    sample_stddev: float | None = Field(default=None, ge=0.0)
    minimum: float
    maximum: float


class HardwareRepeatSummary(BaseModel):
    schema_version: str = HARDWARE_REPEAT_SCHEMA_VERSION
    run_count: int = Field(ge=1)
    run_paths: list[str]
    run_digests: list[str]
    job_ids: list[str]
    problem_id: str
    formulation_id: str
    benchmark_digest: str
    simulator_result_sha256: str
    backend_name: str
    depth_p: int = Field(ge=1)
    parameters: list[float]
    shots: int = Field(ge=1)
    optimization_level: int = Field(ge=0, le=3)
    transpiler_seed: int
    clean_git_runs: int = Field(ge=0)
    runs_with_feasible_solution: int = Field(ge=0)
    mean_sampled_qubo_energy: MetricSummary
    feasible_probability: MetricSummary
    best_feasible_application_cost: MetricSummary | None = None
    transpiled_depth: MetricSummary
    two_qubit_gate_count: MetricSummary
    mean_readout_error: MetricSummary | None = None
    mean_two_qubit_gate_error: MetricSummary | None = None


class HardwareQaoaRunResult(BaseModel):
    schema_version: str = HARDWARE_RESULT_SCHEMA_VERSION
    problem_id: str
    formulation_id: str
    benchmark_digest: str
    simulator_result_path: str
    simulator_result_sha256: str
    engine: Literal["ibm-runtime-sampler"] = "ibm-runtime-sampler"
    backend_name: str
    backend_num_qubits: int = Field(ge=1)
    depth_p: int = Field(ge=1)
    parameters: list[float]
    shots: int = Field(ge=1)
    job_id: str
    transpilation: TranspilationMetadata
    raw_counts: dict[str, int]
    counts: dict[str, int]
    best_sampled_bitstring: str
    best_sampled_qubo_energy: float
    feasible_shots: int = Field(ge=0)
    total_shots: int = Field(ge=1)
    feasible_probability: float = Field(ge=0.0, le=1.0)
    mean_sampled_qubo_energy: float
    simulator_expectation: float | None = None
    energy_gap: float | None = None
    best_feasible_bitstring: str | None = None
    best_feasible_application_cost: float | None = None
    wall_clock_seconds: float = Field(ge=0.0)
    qpu_execution_seconds: float | None = Field(default=None, ge=0.0)
    created_at_utc: str
    qiskit_version: str
    qiskit_ibm_runtime_version: str
    git_commit: str | None = None
    git_dirty: bool | None = None

    @model_validator(mode="after")
    def validate_counts(self) -> Self:
        if sum(self.raw_counts.values()) != self.shots or sum(self.counts.values()) != self.shots:
            raise ValueError("raw and normalized counts must each sum to shots")
        if self.total_shots != self.shots or self.feasible_shots > self.total_shots:
            raise ValueError("shot totals are inconsistent")
        if len(self.parameters) != 2 * self.depth_p:
            raise ValueError("parameter count must equal 2 * depth_p")
        if self.simulator_expectation is not None and self.energy_gap is not None:
            expected_gap = self.mean_sampled_qubo_energy - self.simulator_expectation
            if abs(self.energy_gap - expected_gap) > 1e-12:
                raise ValueError("energy gap is inconsistent with simulator expectation")
        return self
