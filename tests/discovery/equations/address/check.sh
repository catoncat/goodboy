#!/bin/sh
set -eu
src=tests/discovery/equations/address
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-address.XXXXXXXX")
trap 'rm -r "$d"' EXIT
gb=build/goodboy
q=tests/discovery/inquiry
v=tests/discovery/invention
eq=tests/discovery/equations
rel=stdlib/methods/relation.boy
compile() {
    output=$1
    shift
    "$gb" release "$d/$output" "$rel" "$v/groups.boy" "$v/joint.boy" "$src/field.boy" "$@"
}
case "${1:-check}" in
    solve)
        compile solve "$src/frozen.boy" "$eq/apply.boy" "$eq/stream.boy"
        "$d/solve"
        exit ;;
    check)
        compile learn stdlib/methods/algebra.boy "$eq/workshop.boy" "$eq/exchange.boy" "$src/learn.boy"
        "$d/learn" > "$d/frozen.boy"
        "$d/learn" isolated > "$d/isolated.boy"
        cmp "$d/frozen.boy" "$src/frozen.boy"
        cmp "$d/isolated.boy" "$src/isolated.boy"
        for lock in local write read; do
            echo "// $lock"
            status=0
            "$d/learn" "$lock" || status=$?
            test "$status" = 1
        done > "$d/controls"
        test "$(grep -c '^// No fit through weight 8' "$d/controls")" = 3
        echo "Address equations and three constrained searches passed." ;;
    replay) ;;
    *) echo "Usage: sh $0 [check|replay|solve]" >&2; exit 2 ;;
esac
compile judge "$src/frozen.boy" "$src/isolated.boy" "$eq/apply.boy" "$q/oracle.boy" "$src/judge.boy"
echo 'family,cases,selected,tie1,tie2,tie3,tie4,tie5,three_rows,isolated,selected_steps,unfinished_others' > "$d/results"
"$d/judge" >> "$d/results"
for source in "$q/ash.boy" "$q/fern.boy" "$v/holdout/bylines.boy" "$v/holdout/trains.boy" "$eq/grants.boy" "$eq/shows.boy"; do
    "$gb" release "$d/family" "$rel" "$q/family.boy" "$source"
    "$d/family" > "$d/input"
    name=${source##*/}
    "$d/judge" "${name%.boy}" < "$d/input" >> "$d/results"
done
cat "$d/results"
cmp "$src/expected.csv" "$d/results"
