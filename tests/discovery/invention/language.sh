#!/bin/sh
set -eu
gb=build/goodboy
dir=$(mktemp -d "${TMPDIR:-/tmp}/gb-sift.XXXXXXXX")
trap 'rm -r "$dir"' EXIT
"$gb" run tests/discovery/invention/sift.boy
reject() {
    printf 'fn main() { %s }\n' "$1" > "$dir/bad.boy"
    if "$gb" check "$dir/bad.boy" 2>"$dir/log"; then
        echo "unexpected acceptance of $1" >&2
        exit 1
    fi
    grep -Fq "$2" "$dir/log" || { cat "$dir/log"; exit 1; }
}
reject 'let clock=cpu_us(1u);' 'cpu_us'
reject 'sift w, ok, ex by p in 3, t in 2u { yield true; }' 'expected u32'
reject 'sift w, ok, ex by p in 3u, t in 2 { yield true; }' 'expected u32'
reject 'sift w, ok, ex by p in 3u, t in 2u { yield p; }' 'expected bool'
reject 'sift w, ok, ex by p in 3u, t in 2u { return; yield true; }' 'cannot return'
reject 'sift w, ok, ex by p in 3u, t in 2u { break; yield true; }' 'outside a loop'
reject 'sift w, ok, ex by p in 3u, t in 2u { shrink a, b by i in p { yield true; } yield b; }' 'nested'
