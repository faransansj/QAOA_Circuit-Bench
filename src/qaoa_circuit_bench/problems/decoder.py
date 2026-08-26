"""Encoding and decoding for one-hot block design variables."""

from qaoa_circuit_bench.schema.qubo import QuboArtifact


def variable_index(block: int, architecture_index: int, num_architectures: int) -> int:
    return block * num_architectures + architecture_index


def encode_assignment(assignment: list[str] | tuple[str, ...], architectures: list[str]) -> str:
    bits = [0] * (len(assignment) * len(architectures))
    for block, architecture in enumerate(assignment):
        if architecture not in architectures:
            raise ValueError(f"unknown architecture: {architecture}")
        bits[variable_index(block, architectures.index(architecture), len(architectures))] = 1
    return "".join(str(bit) for bit in bits)


def is_one_hot(bitstring: str, num_blocks: int, num_architectures: int) -> bool:
    if len(bitstring) != num_blocks * num_architectures or set(bitstring) - {"0", "1"}:
        return False
    return all(
        sum(int(bit) for bit in bitstring[start : start + num_architectures]) == 1
        for start in range(0, len(bitstring), num_architectures)
    )


def decode_bitstring(bitstring: str, architectures: list[str], num_blocks: int) -> tuple[str, ...]:
    if not is_one_hot(bitstring, num_blocks, len(architectures)):
        raise ValueError("bitstring violates one-hot block constraints")
    return tuple(
        architectures[bitstring[start : start + len(architectures)].index("1")]
        for start in range(0, len(bitstring), len(architectures))
    )


def variable_map(qubo: QuboArtifact) -> dict[str, str]:
    return {str(variable.index): variable.name for variable in qubo.variables}
