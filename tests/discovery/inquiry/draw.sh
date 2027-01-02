#!/bin/sh
# A single frozen research program receives all families as data.
set -eu
if [ "$#" -eq 0 ]; then
    d=$(mktemp -d "${TMPDIR:-/tmp}/gb-study.XXXXXXXX")
    trap 'rm -r "$d"' EXIT
else
    d=$1
fi
lib=stdlib/methods
src=tests/discovery/inquiry
sh "$src/build.sh" "$d"
build/goodboy release "$d/report" "$src/report.boy"
echo 'family,metric,greedy,vote,reopen,best,reverse,rare,opposite,learned,rule,empty,retest,minimum,ignore,priority' > "$d/results.csv"
for family in draw overlap ash fern; do
    set -- "$lib/relation.boy" "$src/family.boy" "$src/$family.boy"
    if [ "$family" = draw ]; then
        set -- "$@" "$lib/vote.boy" "$src/oracle.boy" "$src/learn.boy"
    fi
    build/goodboy release "$d/generate" "$@"
    "$d/generate" > "$d/$family.in"
    "$d/experiment" < "$d/$family.in" > "$d/$family.csv"
    "$d/compare" < "$d/$family.in" > "$d/$family-branch.csv"
    cat "$d/$family.csv" "$d/$family-branch.csv" | "$d/report" "$family" >> "$d/results.csv"
done
build/goodboy release "$d/permute" "$lib/relation.boy" "$src/renumber.boy"
build/goodboy observe "$src/second/overtones.boy" > "$d/original"
"$d/permute" < "$d/original" > "$d/permuted.in"
"$d/compare" < "$d/permuted.in" > "$d/permuted.csv"
"$d/report" < "$d/permuted.csv" >> "$d/results.csv"
cat "$d/results.csv"
cmp "$d/results.csv" "$src/expected.csv"
