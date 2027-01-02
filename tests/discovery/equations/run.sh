#!/bin/sh
# Read a Relation stream, or compile a supplied generate(i) family separately.
set -eu
src=tests/discovery/equations
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-run.XXXXXXXX")
trap 'rm -r "$d"' EXIT
export TMPDIR="$d"
rel=stdlib/methods/relation.boy
v=tests/discovery/invention
build/goodboy release "$d/solve" "$rel" "$v/groups.boy" "$v/joint.boy" \
    "$src/field.boy" "$src/frozen.boy" "$src/apply.boy" "$src/stream.boy"
if [ "$#" = 0 ]; then
    "$d/solve"
else
    build/goodboy release "$d/family" "$rel" tests/discovery/inquiry/family.boy "$1"
    "$d/family" > "$d/input"
    "$d/solve" < "$d/input"
fi
