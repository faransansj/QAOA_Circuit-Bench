# Limitations

- v0.1.0 is an infrastructure MVP.
- Block architecture selection is not a claim of quantum advantage.
- Analytical proxy area and delay are deterministic cost-model values, not measured synthesis, silicon, timing-closure, power, or post-layout PPA.
- The proxy formulas are intentionally simple: RCA `(area=n, delay=n)`, CLA `(area=1.2n, delay=1+0.5 ceil(log2 n))`, and CSLA `(area=1.6n, delay=1+0.5n)`.
- The application model covers fixed contiguous blocks and three architectures; larger circuit families require new validated canonical problems and formulations.
- Exhaustive raw-QUBO and Ising checks are limited to small variable counts. Larger instances retain exact decoded design-space references only while `3^B` is within budget.
- Generated Verilog is checked by internal arithmetic oracles. Formal tool execution is not claimed when Yosys is absent.
- QPU and noisy-backend results are not part of the core acceptance gate.
- COBYLA smoke performance is stochastic-protocol evidence, not an optimum guarantee.
- Physical interface delay transitions are supported by the formulation but the shipped v0.1 configuration leaves them empty pending measured evidence.
