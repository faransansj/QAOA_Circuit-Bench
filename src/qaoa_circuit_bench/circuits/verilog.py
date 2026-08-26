"""Deterministic synthesizable unsigned-adder Verilog generators."""

import re
from collections.abc import Callable

from qaoa_circuit_bench.schema.problem import ARCHITECTURES


def validate_width(width: int) -> None:
    if width < 1:
        raise ValueError("adder width must be positive")


def module_name(architecture: str, width: int) -> str:
    if architecture not in ARCHITECTURES:
        raise ValueError(f"unknown architecture: {architecture}")
    validate_width(width)
    return f"{architecture}_adder_n{width}"


def _ports(name: str, width: int) -> str:
    return f"""module {name} (
    input  wire [{width - 1}:0] a,
    input  wire [{width - 1}:0] b,
    input  wire cin,
    output wire [{width - 1}:0] sum,
    output wire cout
);"""


def generate_rca(width: int) -> str:
    validate_width(width)
    name = module_name("rca", width)
    return f"""{_ports(name, width)}
    wire [{width}:0] carry;
    assign carry[0] = cin;
    genvar i;
    generate
        for (i = 0; i < {width}; i = i + 1) begin : ripple
            assign sum[i] = a[i] ^ b[i] ^ carry[i];
            assign carry[i+1] = (a[i] & b[i]) |
                                (a[i] & carry[i]) |
                                (b[i] & carry[i]);
        end
    endgenerate
    assign cout = carry[{width}];
endmodule
"""


def generate_cla(width: int) -> str:
    validate_width(width)
    name = module_name("cla", width)
    carry_lines = ["    assign carry[0] = cin;"]
    for bit in range(1, width + 1):
        terms = [f"g[{bit - 1}]"]
        for generated in range(bit - 2, -1, -1):
            prefix = " & ".join(f"p[{index}]" for index in range(bit - 1, generated, -1))
            terms.append(f"({prefix} & g[{generated}])")
        prefix = " & ".join(f"p[{index}]" for index in range(bit - 1, -1, -1))
        terms.append(f"({prefix} & cin)")
        carry_lines.append(f"    assign carry[{bit}] = " + " | ".join(terms) + ";")
    carries = "\n".join(carry_lines)
    return f"""{_ports(name, width)}
    wire [{width - 1}:0] propagate;
    wire [{width - 1}:0] generate_bit;
    wire [{width}:0] carry;
    wire [{width - 1}:0] p = propagate;
    wire [{width - 1}:0] g = generate_bit;
    assign propagate = a ^ b;
    assign generate_bit = a & b;
{carries}
    assign sum = propagate ^ carry[{width - 1}:0];
    assign cout = carry[{width}];
endmodule
"""


def generate_csla(width: int) -> str:
    validate_width(width)
    name = module_name("csla", width)
    if width == 1:
        return f"""{_ports(name, width)}
    assign {{cout, sum}} = a + b + cin;
endmodule
"""
    low = width // 2
    high = width - low
    return f"""{_ports(name, width)}
    wire [{low - 1}:0] sum_low;
    wire carry_low;
    wire [{high - 1}:0] sum_high_0;
    wire [{high - 1}:0] sum_high_1;
    wire carry_high_0;
    wire carry_high_1;
    assign {{carry_low, sum_low}} = a[{low - 1}:0] + b[{low - 1}:0] + cin;
    assign {{carry_high_0, sum_high_0}} =
        a[{width - 1}:{low}] + b[{width - 1}:{low}] + 1'b0;
    assign {{carry_high_1, sum_high_1}} =
        a[{width - 1}:{low}] + b[{width - 1}:{low}] + 1'b1;
    assign sum[{low - 1}:0] = sum_low;
    assign sum[{width - 1}:{low}] = carry_low ? sum_high_1 : sum_high_0;
    assign cout = carry_low ? carry_high_1 : carry_high_0;
endmodule
"""


GENERATORS: dict[str, Callable[[int], str]] = {
    "rca": generate_rca,
    "cla": generate_cla,
    "csla": generate_csla,
}


def generate_mixed(width: int, block_layout: list[int], assignment: list[str]) -> str:
    validate_width(width)
    if sum(block_layout) != width or any(block < 1 for block in block_layout):
        raise ValueError("block layout must be positive and exactly cover the adder width")
    if len(block_layout) != len(assignment):
        raise ValueError("one architecture is required for every block")
    if any(architecture not in ARCHITECTURES for architecture in assignment):
        raise ValueError("unknown architecture in mixed adder assignment")
    dependencies = "\n".join(
        GENERATORS[architecture](block_width)
        for architecture, block_width in sorted(set(zip(assignment, block_layout, strict=True)))
    )
    top = f"mixed_adder_n{width}_" + "_".join(assignment)
    lines = [
        dependencies,
        _ports(top, width),
        f"    wire [{len(block_layout)}:0] carry;",
        "    assign carry[0] = cin;",
    ]
    lsb = 0
    for block, (block_width, architecture) in enumerate(zip(block_layout, assignment, strict=True)):
        msb = lsb + block_width - 1
        lines.extend(
            [
                f"    {module_name(architecture, block_width)} block_{block} (",
                f"        .a(a[{msb}:{lsb}]), .b(b[{msb}:{lsb}]),",
                f"        .cin(carry[{block}]), .sum(sum[{msb}:{lsb}]),",
                f"        .cout(carry[{block + 1}])",
                "    );",
            ]
        )
        lsb = msb + 1
    lines.extend([f"    assign cout = carry[{len(block_layout)}];", "endmodule", ""])
    return "\n".join(lines)


def interface_is_valid(verilog: str, expected_width: int) -> bool:
    required = ["input  wire", " a,", " b,", " cin,", " sum,", " cout", "endmodule"]
    return all(token in verilog for token in required) and bool(
        re.search(rf"input\s+wire\s+\[{expected_width - 1}:0\]\s+a", verilog)
    )
