#!/bin/sh
# Build an independent diagnostic using the same adapter as the training tool.
set -eu
g=${GOODBOY:-"$PWD/build/goodboy"}
b=${g%/*}
t=tools/refine43
[ "$#" -ge 2 ] || { echo 'usage: siblings.sh OUT SPEC.boy...' >&2; exit 2; }
out=$1; shift
case "$out" in -*) out=./$out ;; esac
[ ! -e "$out" ] && [ ! -L "$out" ] || { echo 'expected a new path' >&2; exit 2; }
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-siblings.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"
"$b/goodboy-cc" --experience-shape "$b/action.boy" "$@" > "$tmp/shape.boy"
awk -f "$t/adapter.awk" "$b/action.boy" > "$tmp/lib.boy"
code=$(cat "$t/deletion.law")
case "$code" in ''|*[!0-9]*|????*|0?*) exit 2 ;; esac
[ "$code" -lt 512 ] || exit 2
printf 'fn ap_hypothesis() -> u32 { return %su; }\n' "$code" >> "$tmp/shape.boy"
"$g" release "$out" "$tmp/lib.boy" "$b/experience.boy" "$tmp/shape.boy" "$t/probe.boy" "$t/decide.boy" "$t/features.boy" "$t/select.boy" "$t/budget.boy" "$t/siblings.boy" "$@"
