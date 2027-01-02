#!/bin/sh
# Append verified counterexamples. Keep the prior learner and all old groups.
set -eu
lab=tools/refine43
r=evidence/refine43/probe
out=$1
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-renew.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"
build/goodboy release "$tmp/fit" "$lab/fit.boy"
for name in new replay; do
    cat "$r/pairs.txt" "$out/$name.txt" > "$tmp/input"
    "$tmp/fit" --trace < "$tmp/input" > "$out/$name.trace"
    "$tmp/fit" < "$tmp/input" > "$out/$name.mem"
    tail -1 "$out/$name.trace" | cmp - "$out/$name.mem"
done
