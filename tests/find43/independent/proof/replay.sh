#!/bin/sh
set -eu
s=${1:-$(dirname "$0")/../../../..}
s=$(cd "$s" && pwd)
cd "$(dirname "$0")"
TMPDIR=$(mktemp -d "${TMPDIR:-/tmp}/gpc.XXXXXXXX")
export TMPDIR
cleanup() {
    for f in test generated.c check; do
        if test -f "$TMPDIR/$f"; then unlink "$TMPDIR/$f"; fi
    done
    rmdir "$TMPDIR"
}
trap cleanup EXIT
compile() {
    nice -n 15 "${CC:-cc}" -std=c11 -Wall -Wextra -Werror "$@"
}
compile -O0 -I"$s" -I"$s/compiler" test_gp.c -lm -o "$TMPDIR/test"
nice -n 15 "$TMPDIR/test" > "$TMPDIR/generated.c"
compile -O2 "$TMPDIR/generated.c" -o "$TMPDIR/check"
nice -n 15 "$TMPDIR/check"
