#!/bin/sh
# Run from the repo or source kit root. No model-specific identifiers required.
set -eu
if [ "$#" -lt 2 ]; then
    echo 'usage: sh tests/practice43/challenge.sh MEMORY MODEL.boy [MODEL_ARGUMENTS...]' >&2
    exit 2
fi
g=${GOODBOY:-"$PWD/build/goodboy"}
dir=${g%/*}
mem=$1
model=$2
shift 2
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-challenge.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"
"$g" emit --read-experience "$mem" > "$d/card"
"$dir/goodboy-cc" --experience-shape "$dir/action.boy" "$model" > "$d/shape.boy"
"$g" release "$d/probe" "$dir/action.boy" "$dir/experience.boy" "$d/shape.boy" "$model" tests/practice43/challenge.boy
"$d/probe" "$@" < "$d/card"
