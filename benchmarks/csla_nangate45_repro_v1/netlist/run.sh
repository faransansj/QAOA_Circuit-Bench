#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd)
PKG="$ROOT/benchmarks/csla_nangate45_repro_v1"
LIB="$ROOT/benchmarks/csla4_nangate45_v1/library/NangateOpenCellLibrary_typical.lib"
IMAGE='openroad/orfs@sha256:16470cea1d346bfa245e402108995a4f04a1e54fe7c7bb7441774d7f6a2ece29'
EXPECTED='8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1'
ACTUAL=$(shasum -a 256 "$LIB" | awk '{print $1}')
[ "$ACTUAL" = "$EXPECTED" ] || { echo "Liberty SHA-256 mismatch" >&2; exit 1; }
docker run --rm --platform linux/amd64 -v "$ROOT:/work" "$IMAGE" yosys -q /work/benchmarks/csla_nangate45_repro_v1/netlist/synth.ys
docker run --rm --platform linux/amd64 -v "$ROOT:/work" "$IMAGE" /OpenROAD-flow-scripts/tools/install/OpenROAD/bin/sta -no_splash -exit /work/benchmarks/csla_nangate45_repro_v1/netlist/timing.tcl > "$PKG/netlist/sta_report.txt"
docker run --rm --platform linux/amd64 -v "$ROOT:/work" "$IMAGE" /OpenROAD-flow-scripts/tools/install/OpenROAD/bin/sta -no_splash -exit /work/benchmarks/csla_nangate45_repro_v1/objective/endpoint_paths.tcl > "$PKG/objective/endpoint_paths.txt"
uv run python "$PKG/netlist/summarize.py"
