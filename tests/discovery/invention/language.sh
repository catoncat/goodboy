#!/bin/sh
set -eu
gb=build/goodboy
dir=$(mktemp -d "${TMPDIR:-/tmp}/gb-screen.XXXXXXXX")
trap 'rm -r "$dir"' EXIT
"$gb" run tests/discovery/invention/priorities.boy
reject() {
    printf 'use std.screen; fn main() { %s }\n' "$1" > "$dir/bad.boy"
    if "$gb" check "$dir/bad.boy" 2>"$dir/log"; then
        echo "unexpected acceptance of $1" >&2
        exit 1
    fi
    grep -Fq "$2" "$dir/log" || { cat "$dir/log"; exit 1; }
}
reject 'let clock=cpu_us(1u);' 'cpu_us'
reject 'let s=screen(3,2u);' 'expected u32'
reject 'let s=screen(3u,2);' 'expected u32'
reject 'reply(screen(1u,1u),1u);' 'expected bool'
reject 'reply_at(screen(1u,1u),true,0);' 'expected u32'
