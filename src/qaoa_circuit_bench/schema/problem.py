"""Application problem schemas: the canonical problem, independent of formulation."""

from pydantic import BaseModel, Field, model_validator

ARCHITECTURES = ("rca", "cla", "csla")


class Block(BaseModel):
    index: int
    lsb: int
    msb: int

    @property
    def width(self) -> int:
        return self.msb - self.lsb + 1


class ArchitectureMetric(BaseModel):
    """Deterministic analytical proxy cost for one architecture at one width.

    These are PROXY metrics from an analytical model, not synthesis measurements.
    """

    architecture: str
    width: int
    area: float = Field(gt=0)
    delay: float = Field(gt=0)
    metric_source: str = "analytical_proxy"


class DesignSpace(BaseModel):
    num_blocks: int
    architectures: list[str]
    num_designs: int  # len(architectures) ** num_blocks


class ApplicationSpec(BaseModel):
    """The application problem: what circuit and design space are being optimized."""

    problem_id: str
    domain: str = "classical_combinational"
    function: str = "unsigned_adder"
    optimization_task: str = "block_architecture_selection"
    bit_width: int = Field(gt=0)
    carry_in: bool = True
    blocks: list[Block]
    baseline_architecture: str = "rca"

    @model_validator(mode="after")
    def blocks_partition_bits(self) -> "ApplicationSpec":
        pos = 0
        for i, b in enumerate(self.blocks):
            if b.index != i:
                raise ValueError(f"block index {b.index} != position {i}")
            if b.lsb != pos:
                raise ValueError(f"block {i} lsb {b.lsb} != expected {pos}")
            if b.msb < b.lsb:
                raise ValueError(f"block {i} empty range")
            pos = b.msb + 1
        if pos != self.bit_width:
            raise ValueError(f"blocks cover {pos} bits, expected {self.bit_width}")
        return self


def make_blocks(block_layout: list[int]) -> list[Block]:
    blocks = []
    pos = 0
    for i, w in enumerate(block_layout):
        if w <= 0:
            raise ValueError(f"block width must be positive, got {w}")
        blocks.append(Block(index=i, lsb=pos, msb=pos + w - 1))
        pos += w
    return blocks
