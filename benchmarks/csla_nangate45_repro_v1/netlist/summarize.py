"""Summarize the deterministic mapped baseline without defining an optimization space."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"
LIB = ROOT / "benchmarks/csla4_nangate45_v1/library/NangateOpenCellLibrary_typical.lib"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def liberty_cells(text: str) -> dict[str, tuple[float | None, float | None]]:
    cells: dict[str, tuple[float | None, float | None]] = {}
    for match in re.finditer(r"(?m)^\s*cell\s*\(\s*([^\s)]+)\s*\)\s*\{", text):
        depth = 1
        index = match.end()
        while depth and index < len(text):
            depth += (text[index] == "{") - (text[index] == "}")
            index += 1
        block = text[match.end() : index - 1]
        area = re.search(r"(?m)^\s*area\s*:\s*([0-9.eE+-]+)\s*;", block)
        leakage = re.search(r"(?m)^\s*cell_leakage_power\s*:\s*([0-9.eE+-]+)\s*;", block)
        cells[match.group(1)] = (
            float(area.group(1)) if area else None,
            float(leakage.group(1)) if leakage else None,
        )
    return cells


def main() -> None:
    mapped = json.loads((PKG / "netlist/mapped.json").read_text())
    module = mapped["modules"]["carry_select_adder"]
    cells = module["cells"]
    types = Counter(cell["type"] for cell in cells.values())
    library = liberty_cells(LIB.read_text())
    unsupported = sorted(set(types) - set(library))
    area = sum((library[cell][0] or 0.0) * count for cell, count in types.items())
    leakage = sum((library[cell][1] or 0.0) * count for cell, count in types.items())

    sinks: Counter[int] = Counter()
    drivers: set[int] = set()
    for port in module["ports"].values():
        bits = (bit for bit in port["bits"] if isinstance(bit, int))
        (drivers if port["direction"] == "input" else sinks).update(bits)
    for cell in cells.values():
        for port, bits in cell["connections"].items():
            numeric = [bit for bit in bits if isinstance(bit, int)]
            if cell["port_directions"][port] == "input":
                sinks.update(numeric)
            else:
                drivers.update(numeric)
    fanouts = sorted(sinks[bit] for bit in drivers)
    families = Counter(cell.split("_")[0] for cell in types for _ in range(types[cell]))
    net_bits = {
        bit for net in module["netnames"].values() for bit in net["bits"] if isinstance(bit, int)
    }

    sta = (PKG / "netlist/sta_report.txt").read_text()
    slack = re.findall(r"worst slack max\s+(-?[0-9.]+)", sta)
    tns = re.findall(r"tns max\s+(-?[0-9.]+)", sta)
    arrivals = re.findall(r"(?m)^\s*([0-9.]+)\s+data arrival time\s*$", sta)
    report = {
        "status": "MAPPED_BASELINE",
        "constraint_provenance": "BENCHMARK-DEFINED SYNTHETIC",
        "mapped_cell_count": len(cells),
        "cell_type_breakdown": dict(sorted(types.items())),
        "cell_family_breakdown": dict(sorted(families.items())),
        "netname_count": len(module["netnames"]),
        "unique_net_bit_count": len(net_bits),
        "unsupported_cell_types": unsupported,
        "unmapped_cell_count": sum(count for cell, count in types.items() if cell.startswith("$")),
        "baseline_area_liberty_units": area,
        "baseline_cell_leakage_nw": leakage,
        "fanout": {
            "driven_net_count": len(fanouts),
            "minimum": min(fanouts, default=0),
            "maximum": max(fanouts, default=0),
            "mean": sum(fanouts) / len(fanouts) if fanouts else 0.0,
            "over_synthetic_limit_10": sum(value > 10 for value in fanouts),
        },
        "timing": {
            "parasitics": "NONE",
            "activity_model": "NONE; dynamic power excluded by activity_policy_v1",
            "critical_path_delay_ns": float(arrivals[0]) if arrivals else None,
            "status": "MET" if slack and float(slack[-1]) >= 0 else "VIOLATED_OR_UNAVAILABLE",
            "worst_slack_max_ns": float(slack[-1]) if slack else None,
            "total_negative_slack_max_ns": float(tns[-1]) if tns else None,
            "report": "netlist/sta_report.txt",
        },
        "sha256": {
            "mapped_verilog": sha256(PKG / "netlist/mapped.v"),
            "mapped_json": sha256(PKG / "netlist/mapped.json"),
            "synthesis_config": sha256(PKG / "constraints/synthesis_config.json"),
            "sdc": sha256(PKG / "constraints/baseline.sdc"),
            "liberty": sha256(LIB),
        },
    }
    (PKG / "netlist/baseline_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
