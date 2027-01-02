#!/bin/sh
# Pass the directory produced by replay.sh. Keep its first sample intact.
set -eu
src=tests/discovery/invention
h=$src/holdout
d=$1/holdout
mkdir -p "$d"
cp "$1/search.boy" "$1/direct.boy" "$d/"
set -- "$h/trains.boy" "$h/diodes.boy" "$h/detector.boy" "$h/beacons.boy" \
    "$h/buyers.boy" "$h/voters.boy" "$h/bylines.boy"
sh "$src/evaluate.sh" "$d" "$@" > "$d/results.csv"
cmp "$d/results.csv" "$h/expected.csv"
build/goodboy release "$d/verify-direct" stdlib/methods/relation.boy tests/discovery/inquiry/oracle.boy \
    "$d/search.boy" "$d/direct.boy" "$src/direct/verify.boy"
for path in "$@"; do
    "$d/verify-direct" replay < "$d/$(basename "$path" .boy).in"
done
echo 'Compiled and interpreted search agree with the independent optimum on 700 more cases'
