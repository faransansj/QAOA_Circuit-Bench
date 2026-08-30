import hashlib
import json
from pathlib import Path

import yaml


def test_path_b_v1_is_frozen_without_hardware_submission():
    root = Path(__file__).parents[2]
    benchmark = root / "benchmarks/csla_nangate45_repro_v1"
    manifest = json.loads((benchmark / "manifest.json").read_text())
    gates = json.loads((benchmark / "validation/gates.json").read_text())
    validation = yaml.safe_load((root / "protocols/benchmark_validation_v1.yaml").read_text())
    small_scale = yaml.safe_load((root / "protocols/small_scale_validation_v1.yaml").read_text())
    forensic = yaml.safe_load((root / "protocols/csla109_scaling_v1.yaml").read_text())

    assert manifest["research_path"] == "B_MAIN"
    assert manifest["status"] == "FROZEN"
    assert manifest["full_variable_count"] == 142
    assert manifest["canonical_counts"] == {"compact_v1": 142, "one_hot_v1": 231}
    assert manifest["legacy_placeholder_mapping_reused"] is False
    assert manifest["synthetic_substitution"] is False
    assert manifest["benchmark_digest"]
    assert manifest["qpu_jobs_submitted"] == 0
    assert manifest["activity_policy"] == {
        "artifact": "objective/activity_policy_v1.json",
        "dynamic_power_in_objective": False,
        "dynamic_power_weight": 0.0,
        "status": "FIXED_FOR_BENCHMARK_V1",
        "switching_activity": "NONE",
    }
    for artifact in manifest["files"]:
        path = benchmark / artifact["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == artifact["sha256"]

    assert gates["freeze_allowed"] is True
    assert all(gate["status"] == "PASS" for gate in gates["gates"])
    assert validation["current_result"]["freeze_allowed"] is True
    assert validation["current_result"]["benchmark_digest"] == manifest["benchmark_digest"]
    assert small_scale["status"] == "SUPERSEDED_AS_RESEARCH_PLAN"
    assert small_scale["superseded_by"] == "protocols/encoding_development_v1.yaml"
    assert small_scale["qpu_submission"] == "forbidden"
    assert forensic["research_path"] == "A_BACKGROUND"
    assert forensic["blocks_main_path_b"] is False
    assert set(forensic["current_findings"].values()) == {"NOT_FOUND"}
