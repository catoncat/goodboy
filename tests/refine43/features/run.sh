#!/bin/sh
# From the repository root, after building the Goodboy kit.
set -eu
src=$(CDPATH= cd "$(dirname "$0")" && pwd)
g=${GOODBOY:-"$PWD/build/goodboy"}
b=${g%/*}
t=tools/refine43
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-features.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"

awk -f "$t/adapter.awk" "$b/action.boy" > "$tmp/adapted.boy"
"$b/goodboy-cc" --experience-shape "$b/action.boy" "$src/model.boy" > "$tmp/shape.boy"
"$g" release "$tmp/test" "$tmp/adapted.boy" "$b/experience.boy" "$tmp/shape.boy" \
    "$t/decide.boy" "$t/probe.boy" "$t/features.boy" "$src/model.boy" "$src/check.boy"
(cd "$tmp" && python3 -B "$src/verify.py")
