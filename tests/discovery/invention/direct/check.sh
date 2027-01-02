#!/bin/sh
set -eu
src=${0%/*}
tmp=$1
work=$(mktemp -d "$tmp/direct.XXXXXXXX")
trap 'rm -r "$work"' EXIT

build/goodboy build "$work/emit" "$tmp/policy.boy" "$src/specialize.boy" "$src/emit.boy"
check() {
    "$work/emit" "$@" > "$work/direct.boy"
    build/goodboy build "$work/check" stdlib/methods/relation.boy tests/discovery/inquiry/oracle.boy \
        "$tmp/search.boy" "$work/direct.boy" "$src/verify.boy"
    "$work/check" "$@"
}

check '' R + L S
check R 'L++R0R' '' 'H?' 'S?'
check H RR + L+ SS
check H '++0R0' '' L+ 'SH?'
check
cmp "$work/direct.boy" "$tmp/direct.boy"
for family in ash fern panels phase tags paging; do
    "$work/check" replay < "$tmp/$family.in"
done
build/goodboy check --method="$tmp/native.boy" --limit=2 examples/rotations.boy
echo 'Direct controller agrees on all six families and five program tables'
