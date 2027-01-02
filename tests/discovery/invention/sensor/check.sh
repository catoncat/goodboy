#!/bin/sh
# Run after the reference build. A fresh training procedure receives
# prices, never the reference sensor, its labels or the policy words.
set -eu
src=tests/discovery/invention
lib=$src/sensor
d=$1
build/goodboy release "$d/gates" stdlib/methods/relation.boy "$lib/gates.boy" \
    "$lib/memory.boy" "$lib/invent.boy" "$lib/test.boy"
"$d/gates" emit > "$d/inferred.boy"
cat "$lib/gates.boy" "$d/inferred.boy" "$lib/adapter.boy" > "$d/sensor.boy"
sh "$src/build.sh" "$d/independent" "$d/sensor.boy"
cmp "$d/policy.boy" "$d/independent/policy.boy"
"$d/gates"
build/goodboy check --method="$d/independent/method.boy" --limit=2 examples/rotations.boy
sh "$src/evaluate.sh" "$d/independent" tests/discovery/inquiry/ash.boy tests/discovery/inquiry/fern.boy \
    "$src/panels.boy" "$src/phase.boy" "$src/tags.boy" "$src/paging.boy" > "$d/second.csv"
cmp "$d/summary.csv" "$d/second.csv"
for family in ash fern panels phase tags paging; do
    cmp "$d/$family.csv" "$d/independent/$family.csv"
done
echo 'Same induced controller and scores with the learned sensor'
