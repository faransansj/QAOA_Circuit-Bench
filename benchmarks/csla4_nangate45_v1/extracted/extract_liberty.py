#!/usr/bin/env python3
"""Extract provenance-safe NanGate cell summaries without choosing CSLA options."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
LIBERTY = ROOT / "library/NangateOpenCellLibrary_typical.lib"
CELL_PATTERN = re.compile(r"(?m)^\s*cell\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{")
PIN_PATTERN = re.compile(r"(?m)^\s*pin\s*\(\s*([A-Za-z0-9_]+)\s*\)\s*\{")
TIMING_PATTERN = re.compile(r"(?m)^\s*timing\s*\([^)]*\)\s*\{")
TABLE_PATTERN = re.compile(r"(?m)^\s*(cell_rise|cell_fall)\s*\([^)]*\)\s*\{")
CANDIDATE_PATTERN = re.compile(r"^(XOR2|AND2|OR2|MUX2|BUF)_X\d+$")
NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"


def block_at(text: str, open_brace: int) -> str:  # noqa: C901
    depth = 0
    quote = False
    escaped = False
    line_comment = False
    block_comment = False
    index = open_brace
    while index < len(text):
        char = text[index]
        nxt = text[index + 1] if index + 1 < len(text) else ""
        if line_comment:
            if char == "\n":
                line_comment = False
        elif block_comment:
            if char == "*" and nxt == "/":
                block_comment = False
                index += 1
        elif quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quote = False
        elif char == "/" and nxt == "/":
            line_comment = True
            index += 1
        elif char == "/" and nxt == "*":
            block_comment = True
            index += 1
        elif char == '"':
            quote = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace : index + 1]
        index += 1
    raise ValueError(f"unclosed Liberty block at byte {open_brace}")


def blocks(text: str, pattern: re.Pattern[str]) -> list[tuple[re.Match[str], str]]:
    return [
        (match, block_at(text, text.find("{", match.start()))) for match in pattern.finditer(text)
    ]


def scalar(block: str, name: str) -> float | None:
    match = re.search(rf"(?m)^\s*{re.escape(name)}\s*:\s*({NUMBER})\s*;", block)
    return float(match.group(1)) if match else None


def attribute(block: str, name: str) -> str | None:
    match = re.search(rf'(?m)^\s*{re.escape(name)}\s*:\s*(?:"([^"]+)"|([^;\s]+))\s*;', block)
    return (match.group(1) or match.group(2)) if match else None


def table_values(table: str) -> list[float]:
    values_match = re.search(r"values\s*\((.*?)\)\s*;", table, re.DOTALL)
    if not values_match:
        return []
    return [float(value) for value in re.findall(NUMBER, values_match.group(1))]


def extract() -> tuple[list[dict[str, object]], list[dict[str, object]], list[dict[str, object]]]:
    text = LIBERTY.read_text(encoding="utf-8")
    cells: list[dict[str, object]] = []
    pins: list[dict[str, object]] = []
    arcs: list[dict[str, object]] = []
    for cell_match, cell_block in blocks(text, CELL_PATTERN):
        cell_name = cell_match.group(1)
        family_match = CANDIDATE_PATTERN.fullmatch(cell_name)
        if not family_match:
            continue
        family = family_match.group(1)
        cell_arcs = 0
        rise_values: list[float] = []
        fall_values: list[float] = []
        for pin_match, pin_block in blocks(cell_block, PIN_PATTERN):
            pin_name = pin_match.group(1)
            direction = attribute(pin_block, "direction")
            if direction == "input":
                pins.append(
                    {
                        "cell": cell_name,
                        "family": family,
                        "pin": pin_name,
                        "capacitance_ff": scalar(pin_block, "capacitance"),
                        "rise_capacitance_ff": scalar(pin_block, "rise_capacitance"),
                        "fall_capacitance_ff": scalar(pin_block, "fall_capacitance"),
                    }
                )
            for _, timing_block in blocks(pin_block, TIMING_PATTERN):
                related_pin = attribute(timing_block, "related_pin")
                timing_sense = attribute(timing_block, "timing_sense")
                timing_type = attribute(timing_block, "timing_type")
                arc_rise: list[float] = []
                arc_fall: list[float] = []
                for table_match, table_block in blocks(timing_block, TABLE_PATTERN):
                    values = table_values(table_block)
                    if table_match.group(1) == "cell_rise":
                        arc_rise.extend(values)
                        rise_values.extend(values)
                    else:
                        arc_fall.extend(values)
                        fall_values.extend(values)
                if arc_rise or arc_fall:
                    cell_arcs += 1
                    arcs.append(
                        {
                            "cell": cell_name,
                            "family": family,
                            "to_pin": pin_name,
                            "related_pin": related_pin,
                            "timing_sense": timing_sense,
                            "timing_type": timing_type,
                            "cell_rise_min_ns": min(arc_rise) if arc_rise else None,
                            "cell_rise_max_ns": max(arc_rise) if arc_rise else None,
                            "cell_fall_min_ns": min(arc_fall) if arc_fall else None,
                            "cell_fall_max_ns": max(arc_fall) if arc_fall else None,
                        }
                    )
        cells.append(
            {
                "cell": cell_name,
                "family": family,
                "area_um2": scalar(cell_block, "area"),
                "cell_leakage_power_nw": scalar(cell_block, "cell_leakage_power"),
                "input_pin_count": sum(1 for pin in pins if pin["cell"] == cell_name),
                "timing_arc_count": cell_arcs,
                "cell_rise_min_ns": min(rise_values) if rise_values else None,
                "cell_rise_max_ns": max(rise_values) if rise_values else None,
                "cell_fall_min_ns": min(fall_values) if fall_values else None,
                "cell_fall_max_ns": max(fall_values) if fall_values else None,
            }
        )
    return cells, pins, arcs


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"no rows extracted for {path.name}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    cells, pins, arcs = extract()
    expected_families = {"XOR2", "AND2", "OR2", "MUX2", "BUF"}
    if {str(cell["family"]) for cell in cells} != expected_families:
        raise ValueError("required candidate cell families are incomplete")
    write_csv(ROOT / "extracted/candidate_cells.csv", cells)
    write_csv(ROOT / "extracted/input_pin_capacitance.csv", pins)
    write_csv(ROOT / "extracted/timing_arc_summary.csv", arcs)
    payload = {
        "schema_version": "1.0",
        "source": "library/NangateOpenCellLibrary_typical.lib",
        "corner": "typical/TypTyp",
        "voltage_v": 1.1,
        "temperature_c": 25.0,
        "units": {"area": "um^2", "leakage_power": "nW", "capacitance": "fF", "timing": "ns"},
        "scope": "unassigned candidate cells only; not an approved 109-variable option mapping",
        "cells": cells,
    }
    (ROOT / "extracted/candidate_cells.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"extracted {len(cells)} cells, {len(pins)} input pins, {len(arcs)} timing arcs")


if __name__ == "__main__":
    main()
