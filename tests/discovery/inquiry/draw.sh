#!/bin/sh
# A single frozen research program receives all families as data.
set -eu
d=$1
lib=stdlib/methods
src=tests/discovery/inquiry
for family in draw overlap ash fern; do
    test -f "$src/$family.boy" || continue
    set -- "$lib/relation.boy" "$src/family.boy" "$src/$family.boy"
    if [ "$family" = draw ]; then
        set -- "$@" "$lib/vote.boy" "$src/oracle.boy" "$src/learn.boy"
    fi
    build/goodboy release "$d/generate" "$@"
    "$d/generate" > "$d/$family.in"
    "$d/experiment" < "$d/$family.in" > "$d/$family.csv"
    "$d/compare" < "$d/$family.in" > "$d/$family-branch.csv"
    echo "$family"
    tail -1 "$d/$family.csv"
    tail -1 "$d/$family-branch.csv"
done
