#!/bin/sh
set -eu
case "$0" in
    */*) here=${0%/*} ;;
    *) here=. ;;
esac
case "${1:-}" in
    check|emit|derive) exec "$here/next-cc" "$@" ;;
    run|build) mode=$1; shift ;;
    *) echo 'usage: goodboy check|derive|emit|run [OPTIONS] FILE.boy  or  goodboy build OUTPUT [OPTIONS] FILE.boy' >&2; exit 2 ;;
esac
parent=${TMPDIR:-/tmp}
if [ "$mode" = build ]; then
    [ "$#" -ge 2 ] || { echo 'expected OUTPUT and FILE.boy' >&2; exit 2; }
    out=$1; shift
    case "$out" in -*) out=./$out ;; esac
    if [ -e "$out" ] || [ -L "$out" ]; then echo 'choose a new output path' >&2; exit 2; fi
    parent=$(dirname "$out")
fi
work=$(mktemp -d "$parent/gb-next.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
"$here/next-cc" emit "$@" > "$work/program.c"
"${CC:-cc}" -std=c11 -O2 -Wall -Wextra -Werror "$work/program.c" -o "$work/program"
if [ "$mode" = build ]; then
    ln "$work/program" "$out"
else
    "$work/program"
fi
