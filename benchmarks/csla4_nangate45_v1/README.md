# CSLA4 NanGate45 raw benchmark provenance package v1

This package is a pre-QUBO provenance audit for the proposed 109-variable 4-bit CSLA benchmark. It contains no synthetic replacement values and does not authorize QUBO generation or QPU execution.

## Status

`PARTIAL_BLOCKED`

Acquired:

- a commit-pinned `NangateOpenCellLibrary_typical.lib` mirror;
- exact internal library revision, units, typical/TypTyp corner, 1.10 V, and 25 °C metadata;
- extracted area, leakage, input-pin capacitance, and raw timing-table extrema for available XOR2, AND2, OR2, MUX2, and BUF drive-strength candidates; and
- the existing 109-variable structural registry with its source commit and digest.

Blocked:

- exact source RTL corresponding to the existing 109-variable definition;
- exact synthesized gate-level netlist and synthesis provenance;
- authoritative mapping from every placeholder option to a concrete NanGate cell;
- authoritative mapping from the 10 insertion variables to nets and inserted buffer cells;
- SDC, driving cells, output loads, switching activity, and parasitic assumptions; and
- proof that the acquired Liberty file is the exact file used by the unavailable original study.

## Extraction semantics

`extracted/extract_liberty.py` uses only the Python standard library. It extracts literal values from the pinned Liberty file. Timing columns are minima and maxima across tabulated `cell_rise` and `cell_fall` values; they are not STA path delays and must not be used as such. Candidate cells are an inventory, not an approved option mapping.

Reproduce extraction from the repository root:

```bash
uv run python benchmarks/csla4_nangate45_v1/extracted/extract_liberty.py
```

Verify all payload hashes:

```bash
shasum -a 256 -c benchmarks/csla4_nangate45_v1/checksums.sha256
```

The package remains blocked before QUBO generation.
