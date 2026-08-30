"""Convert canonical Path B QUBOs to Ising artifacts with offsets preserved."""

from pathlib import Path

from qaoa_circuit_bench.schema.qubo import QuboArtifact
from qaoa_circuit_bench.utils.canonical_json import canonical_dumps

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"


def main() -> None:
    for encoding in ("one_hot_v1", "compact_v1"):
        qubo = QuboArtifact.from_json(PKG / f"qubo/{encoding}/qubo.json")
        ising = qubo.to_ising()
        (PKG / f"ising/{encoding}/ising.json").write_text(
            canonical_dumps(ising.model_dump(mode="json"))
        )


if __name__ == "__main__":
    main()
