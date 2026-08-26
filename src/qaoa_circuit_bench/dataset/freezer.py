"""Validated benchmark freeze operation."""

import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from qaoa_circuit_bench.schema.benchmark import BenchmarkManifest
from qaoa_circuit_bench.utils.canonical_json import write_json

from .checksums import content_hash, verify_checksums, write_checksums
from .generator import generate_benchmark
from .validator import validate_benchmark


def freeze_benchmark(source: Path, destination: Path) -> Path:
    summary = validate_benchmark(source)
    if not summary.mandatory_gates_passed:
        failed = [gate.gate for gate in summary.gates if gate.status != "passed"]
        raise ValueError(f"freeze rejected; mandatory gates failed: {failed}")
    if destination.exists():
        raise FileExistsError(
            f"frozen destination already exists; create a new semantic version: {destination}"
        )
    with tempfile.TemporaryDirectory(prefix="qcb-freeze-determinism-") as temporary:
        replica = Path(temporary) / "replica"
        generate_benchmark(source / "generation_config.yaml", replica)
        replica_summary = validate_benchmark(replica)
        if not replica_summary.mandatory_gates_passed:
            raise ValueError("freeze determinism replica failed validation")
        if content_hash(source) != content_hash(replica):
            raise ValueError("freeze rejected; independent regeneration hash differs")
    shutil.copytree(source, destination)
    manifest_path = destination / "benchmark_manifest.json"
    manifest = BenchmarkManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    frozen = manifest.model_copy(
        update={"status": "frozen", "frozen_at_utc": datetime.now(UTC).isoformat()}
    )
    write_json(manifest_path, frozen.model_dump(mode="json"))
    write_checksums(destination)
    frozen_summary = validate_benchmark(destination, write_summary=False)
    if not frozen_summary.mandatory_gates_passed:
        shutil.rmtree(destination)
        raise ValueError("freeze verification failed")
    write_json(
        destination / "validation_summary.json",
        frozen_summary.model_dump(mode="json"),
    )
    write_checksums(destination)
    final = validate_benchmark(destination, write_summary=False)
    if not final.mandatory_gates_passed or verify_checksums(destination):
        shutil.rmtree(destination)
        raise ValueError("final frozen checksum verification failed")
    return destination
