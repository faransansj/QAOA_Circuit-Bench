"""QAOA protocol configuration independent of quantum SDKs."""

from typing import Literal

from pydantic import BaseModel, Field


class QaoaConfig(BaseModel):
    mode: Literal["statevector", "shot"] = "statevector"
    depth_p: int = Field(default=1, ge=1)
    optimizer: Literal["COBYLA"] = "COBYLA"
    max_iterations: int = Field(default=40, ge=1)
    restarts: int = Field(default=1, ge=1)
    shots: int = Field(default=1024, ge=1)
    persist_probabilities: bool = True
    qaoa_parameter_initialization_seed: int
    classical_optimizer_seed: int
    shot_sampling_seed: int
