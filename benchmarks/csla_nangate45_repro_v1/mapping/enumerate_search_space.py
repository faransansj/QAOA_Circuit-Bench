"""Enumerate natural sizing options and unfrozen buffer-candidate bounds."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PKG = ROOT / "benchmarks/csla_nangate45_repro_v1"
LIB = ROOT / "benchmarks/csla4_nangate45_v1/library/NangateOpenCellLibrary_typical.lib"


def blocks(text: str, pattern: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for match in re.finditer(pattern, text, re.MULTILINE):
        depth = 1
        index = match.end()
        while depth and index < len(text):
            depth += (text[index] == "{") - (text[index] == "}")
            index += 1
        found.append((match.group(1), text[match.end() : index - 1]))
    return found


def signature(cell: str, body: str) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...]] | None:
    inputs: list[str] = []
    outputs: list[tuple[str, str]] = []
    for pin, pin_body in blocks(body, r"^\s*pin\s*\(\s*([^\s)]+)\s*\)\s*\{"):
        direction = re.search(r"\bdirection\s*:\s*(input|output)\s*;", pin_body)
        if not direction:
            continue
        if direction.group(1) == "input":
            inputs.append(pin)
        else:
            function = re.search(r'\bfunction\s*:\s*"([^"]+)"\s*;', pin_body)
            outputs.append((pin, re.sub(r"\s+", "", function.group(1)) if function else ""))
    if not outputs:
        return None
    return tuple(sorted(inputs)), tuple(sorted(outputs))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    mapped_path = PKG / "netlist/mapped.json"
    module = json.loads(mapped_path.read_text())["modules"]["carry_select_adder"]
    liberty = dict(blocks(LIB.read_text(), r"^\s*cell\s*\(\s*([^\s)]+)\s*\)\s*\{"))
    signatures = {
        cell: cell_signature
        for cell, body in liberty.items()
        if (cell_signature := signature(cell, body)) is not None
    }
    equivalent: defaultdict[object, list[str]] = defaultdict(list)
    for cell, cell_signature in signatures.items():
        equivalent[cell_signature].append(cell)

    instances: list[dict[str, object]] = []
    for name, mapped_cell in sorted(module["cells"].items()):
        current = mapped_cell["type"]
        if current not in signatures:
            options: list[str] = []
            reason = "current cell absent from pinned Liberty"
        else:
            options = sorted(equivalent[signatures[current]])
            reason = None if len(options) > 1 else "no alternative drive strength"
        instances.append(
            {
                "instance": name,
                "family": current.rsplit("_X", 1)[0],
                "current_cell": current,
                "legal_sizing_options": options,
                "option_count": len(options),
                "non_optimizable_reason": reason,
            }
        )

    sinks: Counter[int] = Counter()
    cell_outputs: set[int] = set()
    for cell in module["cells"].values():
        for port, bits in cell["connections"].items():
            numeric = [bit for bit in bits if isinstance(bit, int)]
            if cell["port_directions"][port] == "input":
                sinks.update(numeric)
            else:
                cell_outputs.update(numeric)
    primary_outputs = {
        bit
        for port in module["ports"].values()
        if port["direction"] == "output"
        for bit in port["bits"]
        if isinstance(bit, int)
    }
    internal = cell_outputs - primary_outputs
    fanout_distribution = Counter(sinks[bit] for bit in internal)

    optimizable = [item for item in instances if item["option_count"] > 1]
    non_optimizable = [item for item in instances if item["option_count"] <= 1]
    n_sizing = sum(int(item["option_count"]) for item in optimizable)
    report = {
        "schema_version": 1,
        "status": "ENUMERATED_NOT_FROZEN",
        "source_sha256": {"mapped_json": sha256(mapped_path), "liberty": sha256(LIB)},
        "equivalence_rule": (
            "same Liberty input-pin set and exact normalized Boolean function per output pin"
        ),
        "optimizable_instance_count": len(optimizable),
        "non_optimizable_instance_count": len(non_optimizable),
        "non_optimizable_reasons": dict(
            Counter(str(item["non_optimizable_reason"]) for item in non_optimizable)
        ),
        "family_instance_count": dict(Counter(str(item["family"]) for item in instances)),
        "family_legal_sizing_options": {
            family: options
            for family, options in sorted(
                {str(item["family"]): item["legal_sizing_options"] for item in instances}.items()
            )
        },
        "option_count_distribution": dict(
            sorted(Counter(int(item["option_count"]) for item in instances).items())
        ),
        "n_sizing": n_sizing,
        "buffer_analysis": {
            "rule_status": "NOT_FROZEN",
            "cell_output_net_count": len(cell_outputs),
            "primary_output_facing_net_count": len(cell_outputs & primary_outputs),
            "internal_cell_output_net_count": len(internal),
            "internal_fanout_distribution": dict(sorted(fanout_distribution.items())),
            "internal_nets_fanout_at_least_2": sum(sinks[bit] >= 2 for bit in internal),
            "internal_nets_fanout_at_least_3": sum(sinks[bit] >= 3 for bit in internal),
            "internal_nets_over_current_max_fanout_10": sum(sinks[bit] > 10 for bit in internal),
            "n_buffer_range": [0, len(cell_outputs)],
            "range_basis": (
                "lower bound selects no insertion candidates; upper bound permits one binary "
                "insertion decision on every cell-output net, including output-facing nets"
            ),
        },
        "n_aux": 0,
        "n_aux_reason": "one-hot exactly-one penalties are quadratic and need no auxiliary bits",
        "n_natural_range": [n_sizing, n_sizing + len(cell_outputs)],
        "n_total_range": [n_sizing, n_sizing + len(cell_outputs)],
        "full_qaoa_capacity_156": n_sizing + len(cell_outputs) <= 156,
        "capacity_note": "capacity comparison only; routing and depth are not evaluated",
        "instances": instances,
    }
    output = PKG / "mapping/search_space_enumeration.json"
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    with (PKG / "mapping/sizing_instances.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["instance", "family", "current_cell", "option_count", "legal_options"])
        for item in instances:
            writer.writerow(
                [
                    item["instance"],
                    item["family"],
                    item["current_cell"],
                    item["option_count"],
                    "|".join(item["legal_sizing_options"]),
                ]
            )


if __name__ == "__main__":
    main()
