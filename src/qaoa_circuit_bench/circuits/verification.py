"""Adder arithmetic oracles and optional verification capabilities."""

import random
import shutil
from collections.abc import Iterable

from qaoa_circuit_bench.schema.circuit import VerificationRecord
from qaoa_circuit_bench.schema.problem import ARCHITECTURES


def add_unsigned(a: int, b: int, cin: int, width: int) -> tuple[int, int]:
    if width < 1 or a < 0 or b < 0 or a >= 1 << width or b >= 1 << width:
        raise ValueError("operands must fit the positive adder width")
    if cin not in (0, 1):
        raise ValueError("carry-in must be binary")
    total = a + b + cin
    return total & ((1 << width) - 1), total >> width


def simulate_architecture(
    architecture: str, a: int, b: int, cin: int, width: int
) -> tuple[int, int]:
    """Architecture-specific Python model used to check generator logic."""
    add_unsigned(a, b, cin, width)
    if architecture == "rca":
        carry = cin
        value = 0
        for bit in range(width):
            a_bit, b_bit = (a >> bit) & 1, (b >> bit) & 1
            value |= (a_bit ^ b_bit ^ carry) << bit
            carry = (a_bit & b_bit) | (a_bit & carry) | (b_bit & carry)
        return value, carry
    if architecture == "cla":
        propagate = [((a >> bit) ^ (b >> bit)) & 1 for bit in range(width)]
        generate = [((a >> bit) & (b >> bit)) & 1 for bit in range(width)]
        carries = [cin]
        for bit in range(width):
            carries.append(generate[bit] | (propagate[bit] & carries[bit]))
        value = sum((propagate[bit] ^ carries[bit]) << bit for bit in range(width))
        return value, carries[-1]
    if architecture == "csla":
        if width == 1:
            return add_unsigned(a, b, cin, width)
        low_width = width // 2
        low_mask = (1 << low_width) - 1
        low_sum, low_carry = add_unsigned(a & low_mask, b & low_mask, cin, low_width)
        high_width = width - low_width
        high_a, high_b = a >> low_width, b >> low_width
        high_zero = add_unsigned(high_a, high_b, 0, high_width)
        high_one = add_unsigned(high_a, high_b, 1, high_width)
        high_sum, carry = high_one if low_carry else high_zero
        return low_sum | (high_sum << low_width), carry
    raise ValueError(f"unknown architecture: {architecture}")


def simulate_mixed(
    a: int,
    b: int,
    cin: int,
    block_layout: list[int],
    assignment: list[str],
) -> tuple[int, int]:
    if len(block_layout) != len(assignment) or any(width < 1 for width in block_layout):
        raise ValueError("invalid mixed architecture layout")
    value = 0
    carry = cin
    lsb = 0
    for width, architecture in zip(block_layout, assignment, strict=True):
        mask = (1 << width) - 1
        block_sum, carry = simulate_architecture(
            architecture, (a >> lsb) & mask, (b >> lsb) & mask, carry, width
        )
        value |= block_sum << lsb
        lsb += width
    return value, carry


def verify_arithmetic(
    width: int, *, exhaustive: bool, seed: int = 0, random_cases: int = 4096
) -> VerificationRecord:
    if exhaustive:
        cases: Iterable[tuple[int, int, int]] = (
            (a, b, cin) for a in range(1 << width) for b in range(1 << width) for cin in (0, 1)
        )
        method = "python_oracle_exhaustive"
        count = 2 * (1 << (2 * width))
    else:
        rng = random.Random(seed)
        cases = (
            (rng.randrange(1 << width), rng.randrange(1 << width), rng.randrange(2))
            for _ in range(random_cases)
        )
        method = "python_oracle_random"
        count = random_cases
    for a, b, cin in cases:
        expected = add_unsigned(a, b, cin, width)
        for architecture in ARCHITECTURES:
            if simulate_architecture(architecture, a, b, cin, width) != expected:
                return VerificationRecord(
                    method=method,
                    status="failed",
                    detail=f"{architecture} model mismatch for a={a}, b={b}, cin={cin}",
                    num_cases=count,
                )
    return VerificationRecord(
        method=method,
        status="passed",
        detail=(
            "architecture-specific Python models agree with the arithmetic oracle; "
            "generated Verilog execution requires an external simulator"
        ),
        num_cases=count,
    )


def yosys_status() -> VerificationRecord:
    if shutil.which("yosys") is None:
        return VerificationRecord(
            method="yosys_formal_equivalence",
            status="unavailable",
            detail="yosys executable not found",
        )
    return VerificationRecord(
        method="yosys_formal_equivalence",
        status="not_run",
        detail="Yosys is available but formal equivalence was not requested",
    )
