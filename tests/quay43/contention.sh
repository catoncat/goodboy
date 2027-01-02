#!/bin/sh
# Reuse the actual shop functions with a separate caller. Preserve the
# original sequential example and its existing file digests.
set -eu
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-quay-write.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
sed 's/^fn main()/fn sequential_day()/' examples/quay.boy > "$d/shop.boy"
build/goodboy release "$d/run" examples/counter.boy examples/route.boy "$d/shop.boy" tests/quay43/contention.boy
status=0
printf 'stale\n' | "$d/run" > "$d/stale" 2> "$d/error" || status=$?
test "$status" = 2
grep -q 'empty bread basket' "$d/error"
printf 'check\n' | "$d/run" > "$d/check"
for mode in stale check; do
    grep -q '^loaf loaf$' "$d/$mode"
    test "$(grep -c '"code":"sale"' "$d/$mode")" -eq 1
done
head -n 2 "$d/stale" > "$d/first"
head -n 2 "$d/check" | cmp - "$d/first"
grep -q '^conflict$' "$d/check"
grep -q '^remaining=0 till=6$' "$d/check"
echo 'Both proposed the loaf. Stale second write stopped the process. Recheck rejected one sale.'
