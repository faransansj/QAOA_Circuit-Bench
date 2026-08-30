# Candidate search-space enumeration

Status: `ENUMERATED_NOT_FROZEN`.

`enumerate_search_space.py` matches mapped cells to pinned-Liberty cells only when the input-pin set and normalized Boolean function of every output pin are identical. `search_space_enumeration.json` and `sizing_instances.csv` contain the result.

The candidate-net criterion is fixed to internal mapped cell-output nets with cell-sink fanout at least two, producing 24 candidates. It uses neither QPU capacity nor timing/QPU results. The intended encoding is one insertion bit per candidate, but the inserted NanGate45 buffer cell and insertion semantics remain `TBD_REQUIRES_APPROVAL`; therefore the canonical registry and final counts are not frozen. No objective, QUBO, active set, or QAOA protocol is created here.
