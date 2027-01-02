#!/bin/sh
set -eu
src=tests/discovery/algebra
lib=stdlib/methods/algebra.boy
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-algebra.XXXXXXXX")
trap 'rm -r "$d"' EXIT
build/goodboy release "$d/test" "$lib" "$src/verify.boy" "$src/audit.boy" "$src/exhaust.boy"
"$d/test"
build/goodboy release "$d/invalid" "$lib" "$src/verify.boy" "$src/empty.boy"
status=0
"$d/invalid" 2>"$d/error" || status=$?
test "$status" = 2
grep -q 'invalid product shape' "$d/error"
echo 'family,index,states,reduced,prefixes,probes,actions,commuting_pairs' > "$d/rows"
default=no
if [ "$#" = 0 ]; then
    default=yes
    set -- "$src/bottles.boy" "$src/recheck.boy" "$src/struts.boy" "$src/optics.boy"
fi
for sample do
    build/goodboy release "$d/challenge" "$lib" "$src/verify.boy" "$src/study.boy" "$sample"
    "$d/challenge" "$(basename "$sample" .boy)" >> "$d/rows"
done
cat "$d/rows"
if [ "$default" = yes ]; then cmp "$src/expected.csv" "$d/rows"; fi
