import csv
import hashlib
import json
from pathlib import Path


def test_csla109_raw_provenance_package_is_complete_and_honestly_blocked():
    root = Path(__file__).parents[2] / "benchmarks/csla4_nangate45_v1"
    manifest = json.loads((root / "manifest.json").read_text())
    source = json.loads((root / "library/SOURCE.json").read_text())
    registry = json.loads((root / "mapping/structural_registry.json").read_text())

    assert manifest["status"] == "PARTIAL_BLOCKED"
    assert manifest["synthetic_substitution"] is False
    assert manifest["qubo_generated"] is False
    assert manifest["qpu_job_submitted"] is False
    assert manifest["netlist"]["status"] == "BLOCKED"
    assert manifest["constraints"]["status"] == "BLOCKED"
    assert source["characterization_corner"] == "typical"
    assert source["process_corner"] == "TypTyp"
    assert source["voltage_v"] == 1.1
    assert source["temperature_c"] == 25.0
    assert registry["variable_count"] == 109
    assert registry["status"] == "STRUCTURAL_ONLY"

    for artifact in manifest["files"]:
        path = root / artifact["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == artifact["sha256"]

    with (root / "mapping/instance_option_mapping.csv").open() as handle:
        mapping = list(csv.DictReader(handle))
    assert len(mapping) == 109
    assert all(row["status"] == "BLOCKED" for row in mapping)
    assert all(row["mapped_nangate_cell"] == "MISSING" for row in mapping)

    with (root / "extracted/candidate_cells.csv").open() as handle:
        cells = list(csv.DictReader(handle))
    assert {row["family"] for row in cells} == {"XOR2", "AND2", "OR2", "MUX2", "BUF"}
    assert all(row["area_um2"] and row["cell_leakage_power_nw"] for row in cells)
    assert all(row["timing_arc_count"] != "0" for row in cells)
