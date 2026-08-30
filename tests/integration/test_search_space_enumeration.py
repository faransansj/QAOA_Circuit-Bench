import json
import subprocess
import sys
from pathlib import Path


def test_natural_search_space_enumeration_is_reproducible() -> None:
    root = Path(__file__).parents[2]
    script = root / "benchmarks/csla_nangate45_repro_v1/mapping/enumerate_search_space.py"
    subprocess.run([sys.executable, str(script)], cwd=root, check=True)
    report = json.loads(
        (
            root / "benchmarks/csla_nangate45_repro_v1/mapping/search_space_enumeration.json"
        ).read_text()
    )

    assert report["status"] == "ENUMERATED_NOT_FROZEN"
    assert report["optimizable_instance_count"] == 89
    assert report["non_optimizable_instance_count"] == 0
    assert report["option_count_distribution"] == {"2": 36, "3": 53}
    assert report["n_sizing"] == 231
    assert report["buffer_analysis"]["n_buffer_range"] == [0, 89]
    assert report["n_aux"] == 0
    assert report["n_total_range"] == [231, 320]
    assert report["full_qaoa_capacity_156"] is False

    buffer_script = (
        root / "benchmarks/csla_nangate45_repro_v1/mapping/enumerate_buffer_candidates.py"
    )
    subprocess.run([sys.executable, str(buffer_script)], cwd=root, check=True)
    buffer_report = json.loads(
        (
            root / "benchmarks/csla_nangate45_repro_v1/mapping/buffer_candidate_rule_v1.json"
        ).read_text()
    )
    assert buffer_report["status"] == "CANDIDATE_NETS_FIXED_BUFFER_CELL_BLOCKED"
    assert buffer_report["candidate_count"] == 24
    assert buffer_report["fixed_buffer_cell"] == "TBD_REQUIRES_APPROVAL"
    assert all(candidate["sink_count"] >= 2 for candidate in buffer_report["candidates"])
