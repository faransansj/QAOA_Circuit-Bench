"""Benchmark manifest and instance metadata schemas."""

from typing import Literal

from pydantic import BaseModel, Field

MANIFEST_SCHEMA_VERSION = "1.0"


class GeneratorInfo(BaseModel):
    package_version: str
    git_commit: str | None = None
    git_dirty: bool | None = None


class EnvironmentInfo(BaseModel):
    python_version: str
    platform: str
    dependency_lock_sha256: str | None = None


class BenchmarkManifest(BaseModel):
    schema_version: str = MANIFEST_SCHEMA_VERSION
    benchmark_name: str = "qaoa-circuit-opt"
    benchmark_version: str = "0.1.0"
    status: Literal["draft", "frozen"] = "draft"
    domain: str = "classical_combinational"
    functions: list[str] = Field(default_factory=lambda: ["unsigned_adder"])
    optimization_tasks: list[str] = Field(default_factory=lambda: ["block_architecture_selection"])
    objectives: list[str] = Field(default_factory=list)
    generator: GeneratorInfo
    environment: EnvironmentInfo
    instance_count: int = 0
    created_at_utc: str = ""
    frozen_at_utc: str | None = None


class SeedManifest(BaseModel):
    rng_library: str = "numpy"
    bit_generator: str = "PCG64DXSM"
    instance_generation: int
    candidate_generation: int
    split_assignment: int
    qaoa_parameter_initialization: int
    classical_optimizer: int
    shot_sampling: int
    noise_simulation: int
    transpilation: int


class InstanceMetadata(BaseModel):
    problem_id: str
    bit_width: int
    block_layout: list[int]
    num_qubo_variables: int
    num_quadratic_terms: int
    status: str = "draft"
