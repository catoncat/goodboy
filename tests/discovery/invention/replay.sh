#!/bin/sh
set -eu
src=tests/discovery/invention
if [ "$#" = 0 ]; then
    d=$(mktemp -d "${TMPDIR:-/tmp}/gb-invent.XXXXXXXX")
    trap 'rm -r "$d"' EXIT
else
    d=$1
fi
sh "$src/test.sh" "$d"
sh "$src/evaluate.sh" "$d" tests/discovery/inquiry/ash.boy tests/discovery/inquiry/fern.boy \
    "$src/panels.boy" "$src/phase.boy" "$src/tags.boy" "$src/paging.boy"
cmp "$d/summary.csv" "$src/expected.csv"
