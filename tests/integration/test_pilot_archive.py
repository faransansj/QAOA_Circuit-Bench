import hashlib
import json
from pathlib import Path

import yaml


def test_pilot_archive_is_hash_complete_and_main_protocol_is_blocked():
    root = Path(__file__).parents[2]
    archive = root / "results/hardware/pilot_scaling_v1"
    manifest = json.loads((archive / "manifest.json").read_text())
    index = json.loads((archive / "existing_artifact_index.json").read_text())
    protocol = yaml.safe_load((root / "protocols/csla109_scaling_v1.yaml").read_text())

    assert manifest["pilot_only"] is True
    assert manifest["main_sweet_spot_conclusion_eligible"] is False
    assert {run["logical_qubits"] for run in manifest["runs"]} == {6, 12, 24}
    assert len({run["problem_id"] for run in manifest["runs"]}) == 3
    for artifact in index["files"]:
        path = root / artifact["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == artifact["sha256"]

    assert protocol["status"] == "BACKGROUND_FORENSIC_ONLY"
    assert protocol["blocks_main_path_b"] is False
    assert protocol["available_evidence"]["eligible_for_path_b_reuse"] is False
    assert set(protocol["current_findings"].values()) == {"NOT_FOUND"}
