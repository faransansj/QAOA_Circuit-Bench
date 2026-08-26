"""Deterministic JSON serialization for research artifacts."""

import json
import math
from pathlib import Path

type JsonScalar = str | int | float | bool | None
type JsonValue = JsonScalar | list[JsonValue] | dict[str, JsonValue]


def canonicalize(value: object) -> JsonValue:
    """Return a JSON value with deterministic mapping order and finite floats."""
    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"non-finite float in canonical JSON: {value}")
        return 0.0 if value == 0 else value
    if isinstance(value, dict):
        return {
            str(key): canonicalize(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
        }
    if isinstance(value, (list, tuple)):
        return [canonicalize(item) for item in value]
    raise TypeError(f"unsupported canonical JSON value: {type(value).__name__}")


def canonical_dumps(value: object, *, indent: int | None = 2) -> str:
    """Serialize JSON with sorted keys, stable separators, and a final newline."""
    return (
        json.dumps(
            canonicalize(value),
            allow_nan=False,
            ensure_ascii=False,
            indent=indent,
            sort_keys=True,
        )
        + "\n"
    )


def canonical_bytes(value: object) -> bytes:
    """Return compact canonical bytes suitable for hashing."""
    return json.dumps(
        canonicalize(value),
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(canonical_dumps(value), encoding="utf-8")


def read_json(path: Path) -> JsonValue:
    value: object = json.loads(path.read_text(encoding="utf-8"))
    return canonicalize(value)
