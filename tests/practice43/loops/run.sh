#!/bin/sh
# Run from the repository root. Only the reference measurements need Python.
set -eu
gb=${GOODBOY:-build/goodboy}
case "$gb" in /*) ;; *) gb=$PWD/$gb ;; esac
cd "$(dirname "$0")"
dir=$(mktemp -d "${TMPDIR:-/tmp}/gb-loops.XXXXXXXX")
trap 'find "$dir" -depth -delete' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$dir"
lib=$(dirname "$gb")/action.boy
cc=$(dirname "$gb")/goodboy-cc
sed '/^struct ap_Point/,$d' "$lib" > "$dir/types.boy"
"$gb" release "$dir/labels" "$dir/types.boy" mechanism.boy labels.boy
"$gb" release "$dir/read" learn.boy
"$cc" --action-shape "$lib" mechanism.boy > "$dir/entry.boy"
"$gb" release "$dir/synth" "$lib" "$dir/entry.boy" mechanism.boy
collect() {
    n=$1; style=$2; deadline=$((n*n-1))
    "$dir/labels" "$n" "$deadline" "$style" >> "$dir/observed"
    "$dir/synth" "$n" "$deadline" "$style" > "$dir/$style$n.boy"
    "$gb" release "$dir/$style$n" "$dir/$style$n.boy"
    "$dir/$style$n" >> "$dir/observed"
}
collect 3 normal
collect 4 normal
collect 4 swap
collect 5 swap
"$dir/read" < "$dir/observed" > "$dir/hint.boy"
cat "$dir/hint.boy"
"$gb" release "$dir/try" "$dir/types.boy" mechanism.boy "$dir/hint.boy" execute.boy
"$dir/try" 8 63 normal learned
if [ "${1:-}" = check ]; then
    "$gb" release "$dir/hand" "$dir/types.boy" mechanism.boy manual.boy execute.boy
    python3 -B compare.py "$dir"
fi
