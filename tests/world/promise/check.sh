#!/bin/sh
set -eu
d=tests/world/promise
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-agreement.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT HUP INT TERM
build/goodboy release "$tmp/test" "$d/promise_test.boy"
test "$("$tmp/test")" = ok
for case in same back; do
    status=0
    "$tmp/test" "$case" > "$tmp/out" 2> "$tmp/err" || status=$?
    test "$status" = 2
    test ! -s "$tmp/out"
    test -s "$tmp/err"
done
test "$(build/goodboy run "$d/archive.boy")" = 'Retire segments 1 through 2
Retire segments 3 through 4
Check receipts 70 and 80. Keep everything after segment 4'
echo 'Party, order, time, counteroffer and receipt-prefix checks passed.'
