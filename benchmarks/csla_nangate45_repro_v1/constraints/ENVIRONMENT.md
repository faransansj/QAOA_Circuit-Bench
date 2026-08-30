# Synthesis and constraint environment

The synthesis/STA environment is fixed in `synthesis_config.json`. Timing, driver, load, fanout, transition, and no-parasitic values are **BENCHMARK-DEFINED SYNTHETIC** because original study conditions are unavailable. They are benchmark inputs, not production claims.

Activity policy v1 generates no switching vectors and excludes dynamic power from benchmark v1. This avoids inventing a workload-dependent term without provenance. Baseline area and leakage use the pinned Liberty. Timing uses cell arcs and the synthetic I/O environment with no interconnect parasitics.
