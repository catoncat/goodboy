#!/bin/sh
# From the project root, after make -j1 kit.
set -eu
src=${1:-tests/edits43/semantics}
tmp=$(mktemp -d build/edit-check.XXXXXXXX)
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

check() {
    name=$1 expected=$2 status=$3 message=$4
    shift 4
    build/goodboy build "$tmp/app" "$@" "$src/$name.boy"
    got=0
    "$tmp/app" >"$tmp/out" 2>"$tmp/err" || got=$?
    printf '%s\n' "$expected" >"$tmp/want"
    diff -u "$tmp/want" "$tmp/out"
    if [ "$got" -ne "$status" ] || { [ -n "$message" ] && ! grep -Fq "$message" "$tmp/err"; }; then
        cat "$tmp/err" >&2
        echo "$name expected exit $status ($message), got $got" >&2
        exit 1
    fi
}

suite() {
    echo "edit semantics ${1:-default} ($src)"
    check replay '0
1286608618
1286108618
987604321
1286108625' 0 '' "$@"
    check order '6
12
22
19' 0 '' "$@"
    check trap 3 2 'division by zero' "$@"
    check bounds 7 2 '' "$@"
    status=0
    build/goodboy check "$@" "$src/shadow.boy" 2>"$tmp/err" || status=$?
    if [ "$status" -ne 1 ] || ! grep -Fq 'error:' "$tmp/err"; then
        cat "$tmp/err" >&2
        echo "shadow expected a frontend rejection, got $status" >&2
        exit 1
    fi
}

suite
suite --history=batch
