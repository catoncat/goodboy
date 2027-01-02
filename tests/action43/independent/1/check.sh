#!/bin/sh
set -eu

gb=${GOODBOY:-build/goodboy}
here=$(dirname "$0")
work=$(mktemp -d "$PWD/.goodboy-loop.XXXXXXXX")
trap 'rm -rf "$work"' 0
trap 'exit 1' HUP INT TERM
export TMPDIR="$work"

"$gb" plan "$work/controller.boy" "$here/loop.boy" -- clear 15
test -s "$work/controller.boy"
"$gb" release "$work/controller" "$work/controller.boy"
python3 -IB "$here/judge.py" "$work/controller"

reject() {
    out="$work/$1-$2.boy"
    rc=0
    "$gb" plan "$out" "$here/loop.boy" -- "$1" "$2" || rc=$?
    if [ "$rc" -ne 3 ] || [ -e "$out" ] || [ -L "$out" ]; then
        echo "$1 $2: expected exit 3 and no output file, got exit $rc" >&2
        exit 1
    fi
    echo "$1 $2: exit 3, no output file"
}
reject masked 15
reject clear 14
