#!/bin/sh
# Add 'full' to reproduce the longer grammar and deletion controls.
set -eu
src=${0%/*}
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-words.XXXXXXXX")
trap 'rm -r "$d"' EXIT
build/goodboy release "$d/train" stdlib/methods/induce.boy "$src/machine.boy" "$src/learn.boy"
"$d/train" "$@" > "$d/learned.boy"
grep '^//' "$d/learned.boy"
echo 'fn main() { check(1u,first()); check(2u,later()); check(2u,repair()); check(2u,mirrored());' > "$d/main.boy"
if [ "$#" -gt 0 ]; then echo 'check(2u,longer());' >> "$d/main.boy"; fi
echo '}' >> "$d/main.boy"
build/goodboy release "$d/check" "$src/machine.boy" "$src/check.boy" "$d/learned.boy" "$d/main.boy"
"$d/check"
