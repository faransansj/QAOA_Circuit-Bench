import pytest

from qaoa_circuit_bench.circuits.verification import (
    add_unsigned,
    simulate_architecture,
    simulate_mixed,
)
from qaoa_circuit_bench.circuits.verilog import (
    generate_cla,
    generate_csla,
    generate_mixed,
    generate_rca,
    interface_is_valid,
)


@pytest.mark.parametrize(
    ("generator", "widths"),
    [
        (generate_rca, [1, 2, 4, 8]),
        (generate_cla, [2, 4, 8]),
        (generate_csla, [2, 4, 8]),
    ],
)
def test_adder_generators_have_deterministic_valid_interfaces(generator, widths):
    for width in widths:
        first = generator(width)
        assert first == generator(width)
        assert interface_is_valid(first, width)


@pytest.mark.parametrize("width", [1, 2, 4, 8])
def test_unsigned_oracle_exhaustive(width):
    for a in range(1 << width):
        for b in range(1 << width):
            for cin in (0, 1):
                expected = add_unsigned(a, b, cin, width)
                sum_value, cout = expected
                assert sum_value + (cout << width) == a + b + cin
                for architecture in ("rca", "cla", "csla"):
                    assert simulate_architecture(architecture, a, b, cin, width) == expected


def test_mixed_block_adder_connects_architecture_blocks():
    verilog = generate_mixed(8, [2, 2, 4], ["rca", "cla", "csla"])
    assert "rca_adder_n2 block_0" in verilog
    assert "cla_adder_n2 block_1" in verilog
    assert "csla_adder_n4 block_2" in verilog
    assert interface_is_valid(verilog, 8)
    for a, b, cin in [(0, 0, 0), (255, 1, 0), (85, 170, 1), (127, 128, 1)]:
        assert simulate_mixed(a, b, cin, [2, 2, 4], ["rca", "cla", "csla"]) == add_unsigned(
            a, b, cin, 8
        )


@pytest.mark.parametrize(
    ("width", "layout", "assignment"),
    [(4, [2, 1], ["rca", "cla"]), (4, [2, 2], ["rca"]), (4, [2, 2], ["rca", "bad"])],
)
def test_invalid_mixed_layout_is_rejected(width, layout, assignment):
    with pytest.raises(ValueError):
        generate_mixed(width, layout, assignment)
