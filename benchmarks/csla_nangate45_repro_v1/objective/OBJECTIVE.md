# Frozen v1 objective semantics

Benchmark v1 is sizing-only. Buffer insertion is deferred to v2 and dynamic power is excluded.

The minimized physical term is

```text
F = (D_norm + A_norm + L_norm) / 3
```

where each metric uses legal-space min-max normalization. `D` is a frozen additive surrogate: each selected cell's maximum Liberty cell-rise/fall table value is weighted by the fraction of 18 baseline per-output worst paths containing that instance. It is not STA critical-path delay; actual STA timing remains an independent validation metric.

The one-hot constraint uses `lambda * (sum(options)-1)^2`. Lambda is the next representable float above the largest per-instance minimum physical coefficient, which dominates the benefit of omitting a choice. Exact values and source digests are in `objective_v1.json`; coefficients are in `option_coefficients.csv`.

Weights, normalization, criticality, and penalty are frozen before optimization results. Changes require a new benchmark version.
