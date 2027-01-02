#!/bin/sh
# Each specification runs separately, with identical code and budgets.
set -eu
src=tests/discovery/trees
lib=stdlib/methods/trees
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-try.XXXXXXXX")
trap 'rm -r "$d"' EXIT
gb=build/goodboy
for spec do
    echo "Testing $(basename "$spec")"
    "$gb" release "$d/learn" "$lib/net.boy" "$lib/samples.boy" "$lib/basis.boy" "$lib/observe.boy" \
        "$lib/expand.boy" "$lib/compose.boy" "$lib/grow.boy" "$lib/one.boy" "$spec"
    rc=0
    "$d/learn" 1 > "$d/fit.boy" || rc=$?
    if [ "$rc" = 3 ]; then
        grep '^//' "$d/fit.boy"
        echo 'No complete fit'
        continue
    fi
    test "$rc" = 0
    cat "$d/fit.boy"
    "$gb" release "$d/test" "$lib/net.boy" "$lib/basis.boy" "$lib/fold.boy" "$d/fit.boy" \
        "$src/draw.boy" "$spec" "$src/challenge.boy"
    "$d/test"
done
