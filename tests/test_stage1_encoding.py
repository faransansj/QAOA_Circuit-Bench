import pytest

from qaoa_circuit_bench.schema.qubo import (
    QuadraticTerm,
    QuboArtifact,
    QuboMetadata,
    QuboVariable,
)
from qaoa_circuit_bench.stage1_encoding import (
    calibrate_factorized,
    make_components,
    restrict_qubo,
)


def test_restrict_qubo_preserves_offset_and_cross_terms() -> None:
    qubo = QuboArtifact(
        problem_id="SYNTHETIC-test",
        formulation_id="SYNTHETIC-test",
        variables=[QuboVariable(index=index, name=f"x{index}") for index in range(3)],
        linear={"0": 2.0, "1": 3.0, "2": 5.0},
        quadratic=[
            QuadraticTerm(i=0, j=1, value=7.0),
            QuadraticTerm(i=1, j=2, value=11.0),
        ],
        offset=13.0,
        metadata=QuboMetadata(
            num_design_variables=3,
            num_auxiliary_variables=0,
            num_total_variables=3,
        ),
    )

    restricted = restrict_qubo(qubo, [1], [1, 0, 1])

    assert restricted.offset == pytest.approx(20.0)
    assert restricted.linear == {"0": 21.0}
    for active_bit in (0, 1):
        assert restricted.energy((active_bit,)) == pytest.approx(qubo.energy((1, active_bit, 1)))


def test_factorized_summary_does_not_require_full_legal_enumeration() -> None:
    qubo = QuboArtifact(
        problem_id="SYNTHETIC-test",
        formulation_id="SYNTHETIC-test",
        variables=[QuboVariable(index=index, name=f"x{index}") for index in range(2)],
        linear={"0": -1.0, "1": -0.5},
        quadratic=[QuadraticTerm(i=0, j=1, value=2.0)],
        metadata=QuboMetadata(
            num_design_variables=2,
            num_auxiliary_variables=0,
            num_total_variables=2,
        ),
    )
    components = make_components(qubo, [[0, 1]], [[[1, 0], [0, 1]]])

    enumerated = calibrate_factorized(qubo, components, [[0.1, 0.2]], max_iterations=4)
    factorized = calibrate_factorized(
        qubo,
        components,
        [[0.1, 0.2]],
        max_iterations=4,
        enumerate_legal_assignments=False,
    )

    for key in (
        "exact_legal_minimum",
        "exact_legal_maximum",
        "feasible_probability",
        "exact_optimum_hit_probability",
        "modal_legal_bitstring",
        "modal_legal_energy",
        "legal_assignment_count",
    ):
        assert factorized[key] == pytest.approx(enumerated[key])
    assert factorized["near_optimum_hit_probability"] is None
