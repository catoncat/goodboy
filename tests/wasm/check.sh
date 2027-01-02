#!/bin/sh
set -eu
tmp=$(mktemp -d "${TMPDIR:-/tmp}/goodboy-web.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
pair() {
    output=$1
    shift
    build/goodboy release "$tmp/$output" "$@"
    build/goodboy wasm "$tmp/$output.wasm" "$@"
}
pair bytes tests/wasm/bytes.boy
pair calc examples/calc.boy
pair estuary examples/estuary/run.boy
build/goodboy wasm "$tmp/limits.wasm" tests/wasm/limits.boy
node tests/wasm/check.cjs "$tmp"
