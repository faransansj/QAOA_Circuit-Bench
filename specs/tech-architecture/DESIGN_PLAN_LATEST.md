# Research and Phase Plan — Structure-Aware Circuit Benchmarking

## Status and direction

**Status: proposed follow-up plan; all phases below are pending.** This is the repository
execution plan for the [research goals](../../docs/RESEARCH_GOALS.md). It authorizes no
experiment or hardware job. Preserve frozen v0.1.0 and historical reports; new benchmark
definitions require a new semantic version and new validation evidence.

**Research question:** How do application structure, constraint encoding, and execution
noise affect the probability and total cost of obtaining a useful circuit design, when
QAOA is compared with classical methods that exploit the same structure?

The primary contribution should be a trustworthy application-level benchmark and an
empirical account of solver behavior, not an assumed quantum-advantage demonstration.

### Starting evidence and why the direction changes

- The current generator uses `transitions={}`. Stored 24-variable QUBOs contain eight
  independent three-variable one-hot components. Larger variable count is not harder
  global optimization in this family.
- In the 6Q/12Q examples, best application cost 0.975 means a 2.5% weighted proxy gain
  relative to baseline 1.0: area increases 20%, while delay decreases 25%. It is not a
  simultaneous PPA improvement or a physical measurement.
- The first 6Q QPU run found the optimum in 170/4096 shots; the 12Q run in 7/4096.
  Their feasible-only mean costs are about 1.0929 and 1.0944, worse than baseline 1.0.
  Best-of-many success therefore does not establish reliable high-quality sampling.
- For the 6Q case, uniformly sampling valid designs hits the unique optimum with
  probability 1/9, above the observed QPU 170/4096. A fair study must include this
  structure-aware control, not only unconstrained random bitstrings.
- Current arithmetic verification checks Python models, not execution/equivalence of
  emitted Verilog. Existing three-run hardware repeatability is a limited pipeline result.

These observations motivate the phases; they are not results of the proposed experiments.

## Hypotheses and outcome contract

- **H1 — structural difficulty:** component structure and application coupling explain
  solver cost more meaningfully than nominal QUBO width alone.
- **H2 — encoding burden:** a substantial part of sampling inefficiency may come from
  violating the encoding rather than selecting a poor feasible application design.
- **H3 — execution gap:** hardware execution can worsen useful-sample yield relative to
  matched ideal execution; the gap must be separated from ideal algorithm/encoding limits.

Freeze instance splits, seeds, budgets, tuning space, practical effect sizes, accuracy
and numerical tolerances, repetitions, and analysis before final evaluation. Select
sample size from development variance/precision needs, not from opened final outcomes.
All unapproved thresholds are execution blockers, not values to fit after the fact.

### Mandatory scorecard

Report all of the following, not just minimum sampled energy:

1. Feasibility probability and optimal/epsilon-target probability over **all** samples.
2. Best-of-budget cost, feasible-only mean/tail cost, and the mapped baseline cost.
   Label conditional metrics; zero feasible samples is a failure, not a missing row to drop.
3. Raw and normalized area/delay, metric provenance, and the objective weights.
4. Evaluations, optimizer restarts, shots, wall time, memory, compilation and postprocessing
   costs. Report both matched-evaluation and matched-time comparisons separately.
5. Independent components, coupling range/density, coefficient scale, and encoding overhead.
6. Exact certificates or bounds where available; otherwise explicitly best-known targets.
7. Paired effect estimates/intervals across independent instances/runs. Shots within a run
   do not replace independent instances or calibration sessions.

For a fixed circuit with independent shots and success probability `p`, the planning
shot count for at least 95% success is `ceil(log(0.05) / log(1-p))`. Label this as a model,
handle p=0/1 explicitly, include setup cost, and do not apply it to correlated runs or
changing parameters without validation. Timeouts are censored failures, not excluded wins.

## Phase map

| Phase | Work product | Main inference | Claim boundary |
|---|---|---|---|
| P0 | Structure-aware references and complete scorecard | Separate size from difficulty | v0.1 is an infrastructure control |
| P1 | Verified emitted RTL and metric provenance | Establish application validity | Only the verified scope, not silicon |
| P2 | New versioned, justified instance families | Characterize source of difficulty | No hardness claim from width/density alone |
| P3 | Matched ideal solver/encoding experiments | Attribute feasible-yield and quality effects | No hardware or universal advantage inference |
| P4 | Approved paired hardware/ideal study | Estimate execution degradation | Device/circuit/session-specific evidence |
| P5 | Frozen release and untouched confirmation | Support a reproducible benchmark claim | Bound all solver conclusions to tested regimes |

## P0 — Audit structure and establish honest reference metrics

**Work**
- [ ] Compute design-space cardinality before allocation; reject over-limit exact
  enumeration before calling `feasible_designs`, and iterate accepted candidates.
- [ ] Add an uncoupled-block exact solver/reference; validate against small exhaustive
  enumeration and document ties/ground-state degeneracy.
- [ ] Compute QUBO components and distinguish intra-one-hot penalties from real inter-block
  objective couplings. Add these fields to future analysis, not frozen v0.1 payloads.
- [ ] Reevaluate stored counts with the full scorecard, uniform-bit and uniform-feasible
  controls. Derive application metrics independently of the QUBO energy evaluator.
- [ ] Keep historical reports intact; publish any corrected interpretation as a separate
  analysis tied to source digests.

**Required artifacts:** structural audit; reference agreement report; allocation-guard
regression; per-run interpretation table including optimum counts and conditional means.

**Gate / failure action:** exact references agree, resource limits act before expansion,
and score calculations pass small known-count examples. Repair measurement or reference
errors before running new solver comparisons.

**Inference and conditional claim:** “The existing instance family is separable and useful
for pipeline validation; optimum discovery alone is weak evidence at this shot budget.”
This is a benchmark diagnosis, not an argument that all circuit optimization is easy.

**Verification:** extend assertions, then run
`uv run pytest tests/unit/test_reference.py tests/unit/test_qubo.py tests/unit/test_evaluation.py tests/integration/test_dataset_pipeline.py`.

## P1 — Establish that decoded designs are actual correct circuits

**Work**
- [ ] Verify emitted RCA/CLA/CSLA and mixed-design Verilog against arithmetic specifications
  using an external simulator and/or formal equivalence flow. Record which method proves
  which scope; random simulation is not a formal proof.
- [ ] Include intentionally incorrect RTL to ensure the gate detects wrong circuits.
- [ ] Pin tool versions, source hashes, commands, seeds, and expected outputs. Keep missing
  tools blocked/unavailable rather than relabeling Python checks as Verilog execution.
- [ ] Separate analytical proxies from measured synthesis/timing data. If adding measured
  data, retain the library, corner, SDC, mapped netlist, units, and reference design.

**Required artifacts:** RTL verification matrix; failing-negative control; tool/provenance
manifest; metric-source declaration for each instance family.

**Gate / failure action:** required circuit correctness checks pass and the negative control
fails as expected. A missing external tool blocks an RTL-validity claim, not all proxy-only
software work. Physical metrics need their own verified provenance.

**Inference and conditional claim:** “The generated/decoded circuits implement the intended
adder within the documented verification scope.” Proxy experiments remain proxy experiments;
synthesis measurements do not automatically imply post-layout or silicon accuracy.

**Verification:** extend assertions, then run
`uv run pytest tests/unit/test_circuits.py tests/integration/test_dataset_pipeline.py`.

## P2 — Build a scientifically useful new benchmark version

**Work**
- [ ] Define a small progression: uncoupled controls; application-justified adjacent coupling;
  and only if motivated, broader timing/resource constraints. Do not add arbitrary dense
  terms solely to disadvantage classical solvers.
- [ ] Add dynamic programming for adjacent-block models. For other structure, include an
  applicable exact/constraint-aware baseline or explain its absence and limit the claim.
- [ ] Vary one structural axis at a time where possible: component size, coupling range,
  coefficient spread, penalty scale, or encoding overhead. Keep application semantics fixed
  for encoding comparisons and avoid treating replicated independent blocks as hard cases.
- [ ] Create development/tuning/untouched-evaluation splits by underlying application
  identity/family as appropriate, not by duplicate formulations of the same instance.
- [ ] Validate application/formulation consistency and exact references for tractable cases.
  Label larger unsolved cases using bounds/best-known status, not invented ground truth.
- [ ] Freeze a new semantic version with independent regeneration and checksums.

**Required artifacts:** instance-family specification; structural difficulty matrix;
reference certificates/bounds; split/leakage audit; versioned validated dataset.

**Gate / failure action:** every claimed family has application meaning, independent
correctness evidence, reproducible generation, and a fair comparator. If all tested
families remain easy, publish that result; do not claim computational hardness from graphs
or empirical scaling alone.

**Inference and conditional claim:** “This benchmark isolates specified application and
encoding effects, with known reference status.” H1 requires measured solver behavior;
constructing coupled instances alone does not confirm it.

**Verification:** extend assertions, then run
`uv run pytest tests/unit/test_reference.py tests/unit/test_qubo.py tests/property/test_ising.py tests/integration/test_dataset_pipeline.py`.

## P3 — Separate algorithm quality from encoding losses in ideal execution

**Work**
- [ ] Compare QAOA with uncoupled/DP/exact methods when applicable, structured local search,
  uniform valid-design sampling, and uniform bit sampling. Use the same target and fair
  tuning/evaluation budgets, and show setup/optimization costs separately.
- [ ] Freeze depth, penalty, optimizer/restart selections on development instances.
  Optional feasibility-preserving sampling/mixer variants require a bounded preregistered
  ablation; they are not mandatory infrastructure additions.
- [ ] Measure both probability of entering the feasible set and quality within that set.
  If repair is used, report raw and repaired distributions and charge repair cost.
- [ ] Compare matched application problems under any alternative encoding; do not compare
  their raw QUBO energies as if normalization and penalties were identical.
- [ ] Retain failures and uncertainty; do not select the best seed after final evaluation.

**Required artifacts:** ideal quality-cost frontiers; constraint-loss decomposition;
fixed-budget distributions and target-hit curves; ablation/effect report.

**Gate / failure action:** an efficiency claim requires a practically meaningful supported
gain over the strongest applicable baseline, not merely uniform bits. If absent, record
H2's supported or unsupported mechanisms and stop any advantage claim. A separately
motivated hardware degradation study can still proceed with explicit scope and approval.

**Inference and conditional claim:** “For these structures and budgets, observed sampling
losses arise from X (feasibility), Y (within-feasible quality), and Z (optimization cost).”
Any beneficial method/encoding comparison remains restricted to the tested regime.

**Verification:** extend assertions, then run
`uv run pytest tests/unit/test_qaoa.py tests/unit/test_evaluation.py tests/integration/test_scaling_cli.py`.

## P4 — Quantify the hardware execution gap, if separately justified

**Work**
- [ ] Freeze a small instance set and simulator-trained parameters before hardware results.
  Run resource and transpile-only checks, then obtain explicit submission approval.
- [ ] Collect repeated matched ideal/QPU results with layouts, calibrations, raw/canonical
  counts, digests, dirty-tree disclosure, queue/wall time, and actual execution time only
  if provided. Never substitute wall time for QPU execution time.
- [ ] Estimate per-instance changes in feasibility, target-hit probability, useful cost,
  and distribution distance where feasible. Separate ideal width effects from hardware
  degradation; control or disclose changing layouts and calibration sessions.
- [ ] Use run/session-level uncertainty and preregister repetition counts. Treat three
  repeated runs on one instance as limited repeatability, not broad generalization.

**Required artifacts:** approved preview; raw counts and provenance bundles; matched
ideal/hardware delta table; uncertainty and resource-cost report.

**Gate / failure action:** artifact integrity and declared comparison conditions must hold.
If hardware loses its useful-sample advantage or exceeds cost limits, report the measured
boundary; do not keep increasing qubits until a favorable result appears.

**Inference and conditional claim:** “On this device and frozen circuit set, execution
changes useful-sample yield by X with reported uncertainty.” H3 does not imply a universal
noise law, useful physical PPA, or quantum advantage.

**Verification:** offline safety/regression only:
`uv run pytest tests/unit/test_hardware_qaoa.py tests/unit/test_hardware_repeats.py tests/integration/test_hardware_pipeline.py tests/integration/test_repeat_cli.py`.

## P5 — Release and confirm bounded scientific conclusions

**Work**
- [ ] Freeze candidate methods, budgets, targets, analysis, and practical-effect criteria,
  then evaluate untouched instances without further tuning. Account for multiple comparisons.
- [ ] Release generation instructions, verified data, reference status, seeds, negative
  results, and a claim/evidence table. Keep benchmark definitions apart from experiment results.
- [ ] Provide a versioned file-artifact contract for CSLA workflows: ordering, offsets,
  application decoding, schema versions, and hashes. Resolve the duplicate distribution
  name before co-installation and inspect wheel metadata and CLI entry points.

**Required artifacts:** frozen benchmark release; reproduction instructions; held-out
solver comparison; claim/limitation matrix; minimal interchange specification.

**Gate / failure action:** reproducibility and untouched evaluation support the stated
conclusions. A failed solver hypothesis can accompany a successful benchmark release;
do not suppress negative results or weaken release validation to preserve a method claim.

**Target claim, conditional on evidence:** “We provide a reproducible, application-valid
circuit-architecture benchmark and show how structure, encoding, and execution affect
useful-solution yield and cost relative to structure-aware classical references.”
Only add a method-superiority claim where the held-out comparison actually supports it.

**Verification:** `uv run pytest tests/integration/test_dataset_pipeline.py && uv build`;
inspect wheel metadata/CLI entry points separately for any packaging change.

## Dependencies and implementation handoff

P0 → P1 → P2 → P3 → optional P4 → P5. Release confirmation can omit P4 and make simulator-only
claims. External RTL work may proceed alongside P0 after tool/input approval. Coordinate
physical-data provenance with CSLA without merging repositories or creating a shared
framework prematurely. QuTE remains a separate restricted execution-backend project.

All phase commands require their new regression assertions, not just the existing tests.
Before an implementation handoff run:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
uv build
```

Tests cannot substitute for experimental evidence. Record unavailable inputs/tools,
unsolved references, and censored runs explicitly. Nothing in this plan approves QPU cost.
