import json
from pathlib import Path


def test_canonical_encodings_and_parity_gate() -> None:
    root = Path(__file__).parents[2]
    package = root / "benchmarks/csla_nangate45_repro_v1"
    one_hot = json.loads((package / "qubo/one_hot_v1/registry.json").read_text())
    compact = json.loads((package / "qubo/compact_v1/registry.json").read_text())
    parity = json.loads((package / "validation/encoding_parity_v1.json").read_text())

    assert one_hot["variable_count"] == 231
    assert compact["variable_count"] == 142
    assert one_hot["auxiliary_variable_count"] == 0
    assert compact["auxiliary_variable_count"] == 0
    assert parity["status"] == "PASS"
    assert parity["extracted_exact_parity"]["argmin_sets_equal"] is True
    assert parity["one_hot_invalid_states"]["checked_states"] == 337
    assert parity["compact_invalid_states"]["checked_instances"] == 53
    assert parity["qubo_ising_parity"]["offset_preserved"] is True
