#!/bin/sh
# From the repository root, pass a fresh or private build directory.
set -eu
d=$1
mkdir -p "$d"
lib=stdlib/methods
src=tests/discovery/inquiry
gb=build/goodboy
"$gb" release "$d/experiment" "$lib/relation.boy" "$lib/vote.boy" \
    "$src/oracle.boy" "$src/learn.boy" "$src/synthesize.boy" "$src/experiment.boy"
"$gb" release "$d/compare" "$lib/relation.boy" "$lib/branch.boy" "$src/compare.boy"
