#!/bin/sh
# Run from the source root. The compiled generators read no problem files.
set -eu
d=$1
src=tests/discovery/invention
rel=stdlib/methods/relation.boy
gb=build/goodboy
mkdir -p "$d"
"$gb" release "$d/invent" "$src/invent.boy"
"$d/invent" > "$d/guards.boy"
cat stdlib/methods/tape.boy "$src/groups.boy" "${2:-$src/joint.boy}" "$d/guards.boy" "$src/cut.boy" > "$d/runtime.boy"
"$gb" release "$d/induce" "$rel" "$d/runtime.boy" stdlib/methods/induce.boy "$src/induce.boy"
"$d/induce" > "$d/policy.boy"
cat "$d/runtime.boy" "$d/policy.boy" "$src/solver.boy" > "$d/search.boy"
cat "$d/search.boy" "$src/apply.boy" > "$d/method.boy"
"$gb" build "$d/emit" "$d/policy.boy" "$src/direct/specialize.boy" "$src/direct/emit.boy"
"$d/emit" > "$d/direct.boy"
# Keep the record and application primitives. The word interpreter and
# learned program table are unnecessary after specialization.
sed '/^fn execute(/,/^}/d' "$d/runtime.boy" > "$d/support.boy"
cat "$d/support.boy" "$d/direct.boy" "$src/direct/apply.boy" > "$d/native.boy"
