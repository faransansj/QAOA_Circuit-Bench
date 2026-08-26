from itertools import combinations, product

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from qaoa_circuit_bench.formulations.ising_converter import qubo_to_ising
from qaoa_circuit_bench.schema.qubo import (
    QuadraticTerm,
    QuboArtifact,
    QuboMetadata,
    QuboVariable,
)


def make_qubo(linear, couplings, offset=0.0):
    size = len(linear)
    return QuboArtifact(
        problem_id="property",
        formulation_id="qubo_v1",
        variables=[QuboVariable(index=index, name=f"x{index}") for index in range(size)],
        linear={str(index): value for index, value in enumerate(linear)},
        quadratic=[QuadraticTerm(i=i, j=j, value=value) for (i, j), value in couplings.items()],
        offset=offset,
        metadata=QuboMetadata(
            num_design_variables=size,
            num_auxiliary_variables=0,
            num_total_variables=size,
        ),
    )


@pytest.mark.parametrize(
    "qubo",
    [
        make_qubo([2.0], {}, 3.0),
        make_qubo([1.0, -2.0], {(0, 1): 4.0}, -1.0),
    ],
)
def test_single_and_coupled_ising_offsets_match_all_energies(qubo):
    ising = qubo_to_ising(qubo)
    for bits in product((0, 1), repeat=len(qubo.variables)):
        assert ising.energy([1 - 2 * bit for bit in bits]) == pytest.approx(qubo.energy(bits))


@settings(max_examples=30, deadline=None)
@given(
    size=st.integers(min_value=1, max_value=5),
    values=st.lists(
        st.floats(min_value=-5, max_value=5, allow_nan=False, allow_infinity=False),
        min_size=15,
        max_size=15,
    ),
)
def test_random_small_qubo_ising_energy_property(size, values):
    pairs = list(combinations(range(size), 2))
    qubo = make_qubo(values[:size], dict(zip(pairs, values[size:], strict=False)), values[-1])
    ising = qubo_to_ising(qubo)
    for bits in product((0, 1), repeat=size):
        assert ising.energy([1 - 2 * bit for bit in bits]) == pytest.approx(
            qubo.energy(bits), abs=1e-10
        )
