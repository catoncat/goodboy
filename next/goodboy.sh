#!/bin/sh
set -eu
case "$0" in
    */*) here=${0%/*} ;;
    *) here=. ;;
esac

# Select a front end from the first declaration. The finite compiler and
# both native runtimes can operate on a machine without Python.
compile() {
    for src in "$@"; do
        case "$src" in check|derive|emit|-*) continue ;; esac
        if [ -f "$src" ]; then
            while read -r word rest || [ -n "$word" ]; do
                case "$word" in
                    ''|'#'*) continue ;;
                    start) "${PYTHON:-python3}" -B "$here/series.py" "$@"; return ;;
                    *) break ;;
                esac
            done < "$src"
        fi
        break
    done
    "$here/next-cc" "$@"
}

# Keep all arguments after -- for the executable, including the empty word.
emit_program() {
    kept=0
    for arg do
        shift
        if [ "$arg" = -- ]; then
            shift "$(( $# - kept ))"
            break
        fi
        kept=$((kept + 1))
        set -- "$@" "$arg"
    done
    compile emit "$@"
}

case "${1:-}" in
    check|emit|derive) compile "$@"; exit ;;
    run|build) mode=$1; shift ;;
    *) echo 'usage: goodboy check|derive|emit|run [OPTIONS] FILE.boy [-- WORD ...]  or  goodboy build OUTPUT [OPTIONS] FILE.boy' >&2; exit 2 ;;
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
if [ "$mode" = build ]; then
    compile emit "$@" > "$work/program.c"
else
    emit_program "$@" > "$work/program.c"
    while [ "$#" -gt 0 ]; do
        opt=$1; shift
        [ "$opt" != -- ] || break
    done
fi
"${CC:-cc}" -std=c11 -O2 -Wall -Wextra -Werror "$work/program.c" -o "$work/program"
if [ "$mode" = build ]; then
    ln "$work/program" "$out"
else
    "$work/program" "$@"
fi
