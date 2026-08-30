# CSLA RTL source candidates

Status: `APPROVED`

## Selected source

**mostafa-elgendy22/Adder-Subtractor-Circuits** at commit `bfde98cde3b7c827c58b8fbcf6af46432284653b`, using the source-default conventional CSLA configuration `DATA_WIDTH=16`, `BLOCK_SIZE=4`.

Reasons:

- MIT license is explicit.
- The CSLA is parameterized but its checked-in defaults remove an otherwise arbitrary width/block choice.
- The topology is conventional: the first block is one ripple-carry adder; each later block computes carry-in 0 and 1 in parallel and selects with a mux.
- The repository includes a dedicated functional testbench and reusable primitive RTL.
- Commit and file bytes can be pinned independently of repository HEAD.

The source was approved on 2026-08-28 and pinned under `benchmarks/csla_nangate45_repro_v1/rtl/`. This approval does **not** approve synthesis, SDC, physical search space, or objective choices.

## Candidate comparison

| Candidate | Immutable revision | License | Shape | Assessment |
|---|---|---|---|---|
| [mostafa-elgendy22/Adder-Subtractor-Circuits](https://github.com/mostafa-elgendy22/Adder-Subtractor-Circuits) | `bfde98cde3b7c827c58b8fbcf6af46432284653b` | MIT | Parameterized conventional CSLA; defaults 16-bit, 4-bit blocks | **Recommended** |
| [Mostafa-wael/Carry-Select-Adder](https://github.com/Mostafa-wael/Carry-Select-Adder) | `9e8e00aa5e1118cba7fa2fd24758917a0d54573b` | GPL-3.0 | Fixed hierarchy with 4-bit CSLA components | Usable, but fixed and more restrictive license |

Other search results were not promoted because their license, immutable provenance, parameterization, or conventional-CSLA status was weaker or unclear.

## Proposed pinned files

All paths are relative to the recommended repository commit.

| Path | SHA-256 |
|---|---|
| `carry_select_adder/carry_select_adder.v` | `6bcac7656428701c471ae0623ab3ef2d8b2c3264884523fe4638979853c8abab` |
| `ripple_carry_adder/ripple_carry_adder.v` | `5ff750b359e18903e80211414c7c9099948eac7bd96342b084af16d30f18cf50` |
| `primitives/full_adder.v` | `1bb9ef2aab54a432d0c2f367d149448fc5364e9660dfec3141a6c68592cf76e1` |
| `primitives/multiplexer_2x1.v` | `d24fb8113aae3e6c1a46c78c915fd39cfa69dd5c17cb21372a5524666b0eee8e` |
| `carry_select_adder/functional_verification/carry_select_adder_tb.v` | `a999db61d9b77cfb9d2a07b3f204d93ac939b51f1ecce8deb3df171481a802aa` |
| `LICENSE` | `960042b7b69f6fa0335c8bcb61f3fbc1e9e6ccb98f7b833a9989274ce76b0ea5` |

## Binding boundary and preflight

All listed hashes were verified against immutable raw GitHub URLs during binding. Before synthesis, run exhaustive or broad deterministic arithmetic vectors for the approved parameters and reject configurations where `DATA_WIDTH` is not divisible by `BLOCK_SIZE`. Synthesis proceeds only after this functional gate passes.
