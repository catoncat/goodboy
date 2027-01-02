#!/bin/sh
set -eu
src=tests/discovery/trees
lib=stdlib/methods/trees
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-trees.XXXXXXXX")
trap 'rm -r "$d"' EXIT
gb=build/goodboy
lab="$lib/net.boy $lib/samples.boy $lib/basis.boy $lib/observe.boy $lib/expand.boy $lib/compose.boy"
"$gb" release "$d/discover" $lab "$src/radio.boy" "$lib/grow.boy"
"$d/discover" 3 > "$d/actions.boy"
cmp "$d/actions.boy" "$src/actions.boy"
run="$lib/net.boy $lib/basis.boy $lib/fold.boy $d/actions.boy"
"$gb" release "$d/control" $lab "$src/radio.boy" "$src/initial.boy" "$d/actions.boy" \
    "$lib/fold.boy" "$src/joint.boy" "$src/controls.boy"
"$d/control"
"$gb" release "$d/verify" $run "$lib/samples.boy" "$lib/observe.boy" \
    "$src/draw.boy" "$src/radio.boy" "$src/verify.boy"
"$d/verify" 901237
"$d/verify" 618673
"$gb" release "$d/independent" $run "$src/stress.boy"
"$d/independent"
"$gb" release "$d/solve" $run "$src/solve.boy"
for rule in 0 1 2; do
    printf '%s\n3\n0\n7\n0\n0\n6\n10\n0\n4\n15\n' "$rule" | "$d/solve"
done > "$d/results"
printf '10\n15\n7\n' | cmp - "$d/results"
sh "$src/try.sh" "$src/airtime.boy" "$src/festival.boy" "$src/ferries.boy" "$src/trails.boy" > "$d/trials"
grep -E '^(Testing|fields|No complete fit|first mismatch)' "$d/trials" > "$d/summary"
cat "$d/summary"
test "$(grep -c '^No complete fit$' "$d/summary")" = 3
grep -q '^fields 2 exact 256/256$' "$d/summary"
