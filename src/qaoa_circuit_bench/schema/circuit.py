"""Circuit verification status schema."""

from typing import Literal

from pydantic import BaseModel

VerificationStatus = Literal["passed", "failed", "unavailable", "not_run"]


class VerificationRecord(BaseModel):
    method: str  # e.g. "python_oracle_exhaustive", "python_oracle_random", "yosys_equiv"
    status: VerificationStatus
    detail: str = ""
    num_cases: int = 0
