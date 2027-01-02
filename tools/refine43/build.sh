#!/bin/sh
# Invoked from the repository or unpacked source-kit root.
set -eu
g=${GOODBOY:-"$PWD/build/goodboy"}
dir=${g%/*}
test "$#" -ge 3 || { echo 'usage: build.sh MODE OUTPUT SPEC.boy...' >&2; exit 2; }
law=tools/refine43/deletion.law
case "$1" in
    --exact) law=; shift ;;
    --law) law=$2; shift 2 ;;
esac
if [ -z "$law" ]; then code=512
else
    code=$(cat "$law")
    case "$code" in ''|*[!0-9]*|????*|0?*) echo 'invalid traversal' >&2; exit 2;; esac
    [ "$code" -lt 512 ] || { echo 'invalid traversal' >&2; exit 2; }
fi
[ "$#" -ge 3 ] || { echo 'expected mode, output and rules' >&2; exit 2; }
mode=$1; out=$2; shift 2
case "$mode" in judge|explore|sample|challenge|exam|teach) ;; *) echo 'unknown mode' >&2; exit 2;; esac
case "$out" in -*) out=./$out ;; esac
[ ! -e "$out" ] && [ ! -L "$out" ] || { echo 'expected a new path' >&2; exit 2; }
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-refine.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$tmp"
"$dir/goodboy-cc" --experience-shape "$dir/action.boy" "$@" > "$tmp/shape.boy"
awk -f tools/refine43/adapter.awk "$dir/action.boy" > "$tmp/library.boy"
printf 'fn ap_hypothesis() -> u32 { return %su; }\n' "$code" >> "$tmp/shape.boy"
printf 'fn main() -> int { return ap_%s(); }\n' "$mode" >> "$tmp/shape.boy"
"$g" release "$out" "$tmp/library.boy" "$dir/experience.boy" "$tmp/shape.boy" tools/refine43/probe.boy tools/refine43/decide.boy "$@"
