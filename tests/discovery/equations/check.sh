#!/bin/sh
# Run at the repository root. Optional arguments are family generator sources.
set -eu
src=tests/discovery/equations
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-check.XXXXXXXX")
trap 'rm -r "$d"' EXIT
export TMPDIR="$d"
gb=build/goodboy
q=tests/discovery/inquiry
v=tests/discovery/invention
lib=stdlib/methods
compile() {
    output=$1
    shift
    "$gb" release "$d/$output" "$lib/relation.boy" "$v/groups.boy" "$v/joint.boy" "$src/field.boy" "$@"
}
compile learn "$lib/algebra.boy" "$src/workshop.boy" "$src/exchange.boy" "$src/learn.boy"
"$d/learn" > "$d/frozen.boy"
"$d/learn" isolated > "$d/isolated.boy"
"$d/learn" audit > "$d/audit.boy"
cmp "$d/audit.boy" "$d/isolated.boy"
"$gb" release "$d/contrast" "$lib/algebra.boy" "$src/workshop.boy" "$src/exchange.boy" "$src/contrast.boy"
"$d/contrast" > "$d/contrast.log"
cat "$d/contrast.log"
cmp "$d/contrast.log" "$src/exchanges.csv"
cmp "$src/frozen.boy" "$d/frozen.boy"
cmp "$src/isolated.boy" "$d/isolated.boy"
cat "$d/frozen.boy"
for control in fixed single; do
    echo "$control"
    status=0
    "$d/learn" "$control" || status=$?
    test "$status" = 1
done
compile judge "$d/frozen.boy" "$d/isolated.boy" "$lib/tape.boy" "$v/controller.boy" "$q/oracle.boy" "$src/judge.boy"
compile solve "$src/frozen.boy" "$src/apply.boy" "$src/stream.boy"
cat "$v/groups.boy" "$v/joint.boy" "$src/field.boy" "$d/frozen.boy" "$src/apply.boy" > "$d/method.boy"
"$gb" build "$d/answer" --method="$d/method.boy" --limit=2 examples/rotations.boy
printf '0 0\n2 1\n' | "$d/answer" > "$d/output"
printf '0 2\n1 1\n' | cmp - "$d/output"
echo 'family,cases,three_rows,isolated,original,learned,learned_steps,original_steps,both32,both64,both128' > "$d/results"
"$d/judge" >> "$d/results"
default=no
if [ "$#" = 0 ]; then
    default=yes
    set -- "$q/ash.boy" "$q/fern.boy" "$v/holdout/bylines.boy" "$v/holdout/trains.boy" \
        "$src/grants.boy" "$src/shows.boy"
fi
for source do
    "$gb" release "$d/family" "$lib/relation.boy" "$q/family.boy" "$source"
    "$d/family" > "$d/input"
    "$d/solve" < "$d/input" > "$d/labels"
    name=${source##*/}
    cat "$d/input" "$d/labels" | "$d/judge" "${name%.boy}" >> "$d/results"
done
cat "$d/results"
if [ "$default" = yes ]; then cmp "$src/expected.csv" "$d/results"; fi
