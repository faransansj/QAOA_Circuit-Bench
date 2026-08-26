import json
import shutil

import pytest

from conftest import write_small_config
from qaoa_circuit_bench.dataset.checksums import content_hash, verify_checksums
from qaoa_circuit_bench.dataset.freezer import freeze_benchmark
from qaoa_circuit_bench.dataset.generator import generate_benchmark
from qaoa_circuit_bench.dataset.validator import validate_benchmark


def test_generation_is_deterministic_and_valid(tmp_path):
    config = write_small_config(tmp_path / "config.yaml")
    first = generate_benchmark(config, tmp_path / "first")
    second = generate_benchmark(config, tmp_path / "second")
    assert validate_benchmark(first).mandatory_gates_passed
    assert validate_benchmark(second).mandatory_gates_passed
    assert content_hash(first) == content_hash(second)


def test_freeze_checksums_detect_modification(tmp_path):
    config = write_small_config(tmp_path / "config.yaml")
    draft = generate_benchmark(config, tmp_path / "draft")
    validate_benchmark(draft)
    frozen = freeze_benchmark(draft, tmp_path / "v0.1.0")
    assert verify_checksums(frozen) == []
    manifest_path = frozen / "benchmark_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    assert manifest["status"] == "frozen"
    assert manifest["frozen_at_utc"]
    manifest_path.write_text(manifest_path.read_text() + " ")
    assert verify_checksums(frozen) == ["modified: benchmark_manifest.json"]


def test_freeze_rejects_failed_validation(tmp_path):
    config = write_small_config(tmp_path / "config.yaml")
    draft = generate_benchmark(config, tmp_path / "draft")
    bad_qubo = next(draft.glob("instances/*/formulations/qubo_v1/qubo.json"))
    data = json.loads(bad_qubo.read_text())
    data["linear"]["999"] = 1.0
    bad_qubo.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="mandatory gates failed"):
        freeze_benchmark(draft, tmp_path / "frozen")


def test_frozen_destination_cannot_be_overwritten(tmp_path):
    config = write_small_config(tmp_path / "config.yaml")
    draft = generate_benchmark(config, tmp_path / "draft")
    validate_benchmark(draft)
    destination = tmp_path / "v0.1.0"
    freeze_benchmark(draft, destination)
    clone = tmp_path / "clone"
    shutil.copytree(draft, clone)
    with pytest.raises(FileExistsError, match="semantic version"):
        freeze_benchmark(clone, destination)
