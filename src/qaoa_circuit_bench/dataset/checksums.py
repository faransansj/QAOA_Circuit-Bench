"""Artifact checksums and provenance-insensitive content hashes."""

import hashlib
import json
from pathlib import Path

import yaml

from qaoa_circuit_bench.utils.canonical_json import canonical_bytes
from qaoa_circuit_bench.utils.hashing import sha256_file

NONESSENTIAL_KEYS = {
    "created_at_utc",
    "frozen_at_utc",
    "git_commit",
    "git_dirty",
    "solver_runtime_seconds",
    "wall_clock_seconds",
}


def _strip(value: object) -> object:
    if isinstance(value, dict):
        return {
            str(key): _strip(item)
            for key, item in value.items()
            if str(key) not in NONESSENTIAL_KEYS
        }
    if isinstance(value, list):
        return [_strip(item) for item in value]
    return value


def content_hash(root: Path) -> str:
    digest = hashlib.sha256()
    ignored = {"checksums.sha256", "validation_summary.json"}
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root).as_posix()
        if relative in ignored:
            continue
        digest.update(relative.encode())
        if path.suffix == ".json":
            value: object = json.loads(path.read_text(encoding="utf-8"))
            digest.update(canonical_bytes(_strip(value)))
        elif path.suffix in {".yaml", ".yml"}:
            value = yaml.safe_load(path.read_text(encoding="utf-8"))
            digest.update(canonical_bytes(_strip(value)))
        else:
            digest.update(path.read_bytes())
    return digest.hexdigest()


def write_checksums(root: Path) -> Path:
    destination = root / "checksums.sha256"
    lines = [
        f"{sha256_file(path)}  {path.relative_to(root).as_posix()}"
        for path in sorted(item for item in root.rglob("*") if item.is_file())
        if path != destination
    ]
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return destination


def verify_checksums(root: Path) -> list[str]:
    source = root / "checksums.sha256"
    if not source.exists():
        return ["checksums.sha256 is missing"]
    failures = []
    for line in source.read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", maxsplit=1)
        path = root / relative
        if not path.is_file():
            failures.append(f"missing: {relative}")
        elif sha256_file(path) != expected:
            failures.append(f"modified: {relative}")
    return failures
