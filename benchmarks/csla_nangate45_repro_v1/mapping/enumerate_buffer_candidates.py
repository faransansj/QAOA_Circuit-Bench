"""Enumerate topology-selected buffer candidates without choosing a buffer cell."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"
MAPPED = PKG / "netlist/mapped.json"


def main() -> None:
    module = json.loads(MAPPED.read_text())["modules"]["carry_select_adder"]
    drivers: dict[int, tuple[str, str]] = {}
    sinks: defaultdict[int, list[tuple[str, str]]] = defaultdict(list)
    aliases: defaultdict[int, list[str]] = defaultdict(list)

    for name, net in module["netnames"].items():
        for bit in net["bits"]:
            if isinstance(bit, int):
                aliases[bit].append(name)
    for instance, cell in module["cells"].items():
        for pin, bits in cell["connections"].items():
            for bit in bits:
                if not isinstance(bit, int):
                    continue
                if cell["port_directions"][pin] == "output":
                    drivers[bit] = (instance, pin)
                else:
                    sinks[bit].append((instance, pin))

    primary_outputs = {
        bit
        for port in module["ports"].values()
        if port["direction"] == "output"
        for bit in port["bits"]
        if isinstance(bit, int)
    }
    candidates = []
    for bit in sorted(set(drivers) - primary_outputs):
        bit_sinks = sorted(sinks[bit])
        if len(bit_sinks) < 2:
            continue
        driver_instance, driver_pin = drivers[bit]
        candidates.append(
            {
                "candidate_id": f"buffer_netbit_{bit:06d}",
                "net_bit": bit,
                "net_aliases": sorted(aliases[bit]),
                "driver_instance": driver_instance,
                "driver_pin": driver_pin,
                "sink_count": len(bit_sinks),
                "sinks": [{"instance": instance, "pin": pin} for instance, pin in bit_sinks],
            }
        )

    report = {
        "schema_version": 1,
        "status": "CANDIDATE_NETS_FIXED_BUFFER_CELL_BLOCKED",
        "source_mapped_json_sha256": hashlib.sha256(MAPPED.read_bytes()).hexdigest(),
        "candidate_rule": {
            "driver": "mapped standard-cell output",
            "scope": "internal nets only; primary-output-facing nets excluded",
            "minimum_cell_sink_fanout": 2,
            "candidate_order": "ascending Yosys mapped net-bit integer",
            "uses_timing_results": False,
            "uses_qpu_capacity": False,
            "uses_qpu_results": False,
        },
        "candidate_count": len(candidates),
        "encoding_intent": "one insertion bit per candidate net",
        "fixed_buffer_cell": "TBD_REQUIRES_APPROVAL",
        "insertion_semantics": "BLOCKED_UNTIL_FIXED_BUFFER_CELL_APPROVED",
        "n_buffer_expected_after_cell_approval": len(candidates),
        "registry_status": "NOT_FINAL",
        "candidates": candidates,
    }
    (PKG / "mapping/buffer_candidate_rule_v1.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n"
    )
    with (PKG / "mapping/buffer_candidates.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "candidate_id",
                "net_bit",
                "net_aliases",
                "driver_instance",
                "driver_pin",
                "sink_count",
            ]
        )
        for item in candidates:
            writer.writerow(
                [
                    item["candidate_id"],
                    item["net_bit"],
                    "|".join(item["net_aliases"]),
                    item["driver_instance"],
                    item["driver_pin"],
                    item["sink_count"],
                ]
            )


if __name__ == "__main__":
    main()
