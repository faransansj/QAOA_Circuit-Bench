# Circuit Generation

The generators emit deterministic Verilog-2001-style modules with unsigned `a`, `b`, optional `cin`, `sum`, and `cout` ports. Widths and block partitions are validated before text generation.

- RCA emits an explicit full-adder ripple chain.
- CLA emits propagate/generate terms and expanded carry-lookahead equations.
- CSLA computes upper-block candidates for carry 0 and carry 1, then selects with the lower carry.
- Mixed adders instantiate one selected architecture module per contiguous block and connect the carry chain.

For widths through eight, generation records exhaustive Python arithmetic oracle coverage over every `(a,b,cin)`. Larger widths use a deterministic randomized oracle. These checks establish unsigned arithmetic behavior in the internal model. If Yosys is absent, formal equivalence is recorded as `unavailable`; it is never marked passed. A future synthesis-enabled protocol must separately execute compilation and formal checks.
