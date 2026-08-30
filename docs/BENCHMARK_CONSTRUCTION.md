# Reproducible NanGate45 CSLA benchmark construction

## Scope and state model

This document specifies Path B before implementation choices are frozen. Benchmark state is one of `DRAFT`, `PARTIAL_BLOCKED`, `VALIDATED`, or `FROZEN`. A failed or unresolved validation gate prohibits `FROZEN`.

Current state: `FROZEN` for sizing-only benchmark v1 and `compact_v1`.

## Construction specification

| Item | Required frozen definition | Current state |
|---|---|---|
| CSLA RTL | Public source URL, repository commit, file path, file SHA-256, license, top module | Approved and pinned: MIT 16-bit conventional CSLA at commit `bfde98cde3b7c827c58b8fbcf6af46432284653b` |
| Synthesis | Tool binary/version/container digest, scripts, hierarchy handling, flattening policy, optimization passes, deterministic seed | Fixed: digest-pinned ORFS, Yosys 0.67 (`2d1509d1b`), flattened, deterministic synth/ABC, no random seed |
| Liberty/PVT | Commit-pinned NanGate typical Liberty, TypTyp, 1.10 V, 25 °C | Acquired; path/hash binding verified by deterministic synthesis runner |
| Timing constraints | SDC, clock/virtual clock, input/output delays, false/multicycle paths | Fixed as **BENCHMARK-DEFINED SYNTHETIC**: 10 ns virtual clock, zero I/O delays |
| Drivers and loads | Input driving cell/transition and per-output capacitive load | Fixed as **BENCHMARK-DEFINED SYNTHETIC**: `BUF_X1/A`, 3.898636 fF/output |
| Parasitics | None, wire-load, placement estimate, or extracted SPEF; one explicit choice | Fixed: none; timing is cell-arc-only |
| Power model | Static leakage plus approved activity source, vector provenance, and analysis command | Activity policy v1 fixed: no switching vectors; dynamic power excluded; Liberty leakage retained |
| Cell sizing | Exact legal NanGate cells per mapped instance; every cell must exist in pinned Liberty | Enumerated, not frozen: 89 instances; 36×2 options and 53×3 options; natural one-hot sizing `N=231` |
| Buffer insertion | Deterministic candidate-net eligibility, exclusion rules, legal buffer cells, and insertion semantics | Excluded from sizing-only v1; prior 24-net analysis retained for a separately versioned v2 extension |
| Objective | Full-assignment area/timing/power terms, normalization constants, weights, and tie policy fixed before results | Frozen semantics: equal-weight min-max normalized delay surrogate, area, and leakage; dynamic power excluded |
| Constraints | Exactly-one sizing choice per instance; insertion validity; functional and timing feasibility definitions | Sizing exactly-one fixed; derived per-instance-safe penalty λ recorded in `objective_v1.json`; no v1 insertion constraints |
| Variable ordering | Mapped instance hierarchy in bytewise lexical order; within an instance, approved option list order; insertion variables after sizing variables in candidate-net order | `DRAFT`; freeze only after mapping approval |
| Full assignment | Immutable tuple/JSON array of `N` binary values paired with registry digest; canonical bitstring uses variable 0 leftmost | `DRAFT`; reference values unavailable |
| Generation | Clean checkout, pinned tools/assets, deterministic scripts, per-stage manifest/checksum, independent evaluator, validation, freeze | Procedure defined; execution blocked |

Benchmark v1 is sizing-only. Canonical registries fix `N_onehot=231` and `N_compact=142`, with no auxiliary variables. Buffer insertion contributes zero v1 variables and moves to a separately versioned v2 extension. Neither representation was pruned to fit hardware.

## Reproducible pipeline

```text
pinned RTL
  -> deterministic functional tests
  -> pinned synthesis tool/config
  -> mapped gate-level netlist
  -> physical-option registry from pinned Liberty
  -> instance/option and candidate-net mapping
  -> independent full-objective evaluator
  -> objective/constraint artifact
  -> QUBO generator
  -> QUBO artifact with preserved offset
  -> Ising conversion
  -> reference assignment
  -> validation gates
  -> immutable frozen package
```

Every stage records input paths and SHA-256 hashes, command/version/config, output paths and hashes, status, and explicit blockers. Existing application → formulation → QUBO → Ising → execution → result boundaries remain intact.

## Independent evaluator boundary

The full-objective evaluator consumes a frozen full assignment, mapped instances/nets, Liberty-derived data, and frozen analysis conditions. It must not call the QUBO energy function or reuse generated QUBO coefficients. The QUBO generator and evaluator may share immutable input schemas but not the energy-computation implementation.

Parity is tested on deterministic assignments and exhaustively on a small extracted problem. QUBO restriction must preserve offsets.

## Validation gates

1. RTL functional equivalence to the declared CSLA behavior.
2. Mapped netlist parses and passes equivalence checking.
3. Every optimization variable maps to one real instance/option or eligible net/insertion choice.
4. Every candidate cell exists in the pinned Liberty.
5. One-hot and buffer constraints accept all intended choices and reject invalid choices.
6. Reference full assignment is feasible.
7. Independent full-objective evaluation is deterministic.
8. QUBO energy equals independent evaluator plus the documented encoding relation.
9. QUBO and Ising energies agree with offsets for tested assignments.
10. Clean regeneration yields identical file and benchmark digests.
11. A small extracted problem passes exhaustive validation.

Gate evidence is stored under `validation/`. Any non-pass result keeps the package `DRAFT` or `PARTIAL_BLOCKED`.

## Freeze contract

Only a fully passing package may freeze its manifest, source digests, RTL, mapped netlist, registry, option/buffer mappings, objective and constraints, QUBO, Ising, reference assignment, validation evidence, and benchmark digest. After freeze, hardware results cannot change the benchmark definition.

## Encoding and experiment boundary

Benchmark construction does not choose the final compact representation. Stage 1 compares one-hot and compact encodings on identical underlying subproblems and must prove classical equivalence before compact encoding v1 can freeze. Exact Small/Medium/Large calibration sizes remain unset.

Only after benchmark and encoding freeze may Stage 2 run compact scaling on `6, 12, 24, 32, 36, 48, 80, N_compact`, removing values above frozen `N_compact`. Stage 3 later cross-checks one-hot and compact encodings on the same classical subproblem. Active-set selection and parameters above 32Q remain deferred and are not current construction decisions.
