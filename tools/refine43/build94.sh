#!/bin/sh
# Paid-feature research only. Unmodified v93 build.sh remains frozen.
set -eu
g=${GOODBOY:-"$PWD/build/goodboy"}
dir=${g%/*}
t=tools/refine43
[ "$#" -ge 3 ] || { echo 'usage: build94.sh study|audit OUT SPEC.boy...' >&2; exit 2; }
mode=$1; out=$2; shift 2
case "$mode" in study|audit) ;; *) echo 'unknown mode' >&2; exit 2;; esac
case "$out" in -*) out=./$out ;; esac
[ ! -e "$out" ] && [ ! -L "$out" ] || { echo 'expected a new path' >&2; exit 2; }
code=$(cat "${GB_LAW:-$t/deletion.law}")
case "$code" in ''|*[!0-9]*|????*|0?*) echo 'invalid traversal' >&2; exit 2;; esac
[ "$code" -lt 512 ] || { echo 'invalid traversal' >&2; exit 2; }
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-enrich.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"
"$dir/goodboy-cc" --experience-shape "$dir/action.boy" "$@" > "$tmp/shape.boy"
awk -f "$t/adapter.awk" "$dir/action.boy" > "$tmp/library.boy"
printf 'fn ap_hypothesis() -> u32 { return %su; }\n' "$code" >> "$tmp/shape.boy"
printf 'fn main() -> int { return ap_%s(); }\n' "$mode" >> "$tmp/shape.boy"
"$g" release "$out" "$tmp/library.boy" "$dir/experience.boy" "$tmp/shape.boy" \
    "$t/probe.boy" "$t/decide.boy" "$t/features.boy" "$t/select.boy" "$t/budget.boy" "$@"
