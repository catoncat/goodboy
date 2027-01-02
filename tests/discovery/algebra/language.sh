#!/bin/sh
set -eu
gb=build/goodboy
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-classes.XXXXXXXX")
trap 'rm -r "$d"' EXIT
"$gb" release "$d/test" tests/discovery/algebra/classes.boy
"$d/test"
reject() {
    printf 'fn main() { let x=new u32[2u]; %s }\n' "$1" > "$d/source.boy"
    if "$gb" check "$d/source.boy" 2>"$d/err"; then
        echo "unexpected acceptance of $1" >&2
        exit 1
    fi
    grep -Fq "$2" "$d/err" || { cat "$d/err"; exit 1; }
}
reject 'distinguish c, r, f from 1u by i, a in 1u { yield i; }' 'expected [u32]'
reject 'distinguish c, r, f from x by i, a in 1 { yield i; }' 'expected u32'
reject 'distinguish c, r, f from x by i, a in 1u { yield true; }' 'expected u32'
reject 'distinguish c, r, f from x by i, a in 1u { return; yield i; }' 'cannot return'
reject 'distinguish c, r, f from x by i, a in 1u { break; yield i; }' 'outside a loop'
reject 'distinguish c, r, f from x by i, a in 1u { if i==0u { yield a; } yield i; }' 'yield must end'
reject 'distinguish c, r, f from x by i, a in 1u { yield c[i]; }' 'unknown variable'
reject 'distinguish c, r, f from x by i, a in 1u { yield i; } let y=a;' 'unknown variable'
reject 'distinguish c, r, f from x by i, a in 1u { a=1u; yield i; }' 'assign'
reject 'distinguish c, r, f from x by i, a in 1u { rank u, v by j in i { yield j; } yield a; }' 'nested'
trap_case() {
    printf 'fn main() { distinguish c, r, f from new u32[2u] by s, a in %s { yield 2u; } }\n' "$1" > "$d/source.boy"
    "$gb" build "$d/bad" "$d/source.boy"
    rc=0
    "$d/bad" 2>"$d/err" || rc=$?
    test "$rc" = 2
    grep -Fq "$2" "$d/err"
}
trap_case 1u 'transition outside the state set'
trap_case 2147483648u 'transition table too large'
"$gb" release "$d/bounds" tests/discovery/algebra/bounds.boy
for target in first move; do
    rc=0
    if [ "$target" = first ]; then "$d/bounds" 2>"$d/err" || rc=$?
    else "$d/bounds" move 2>"$d/err" || rc=$?
    fi
    test "$rc" = 2
    grep -q 'bounds' "$d/err"
done
reject 'distinguish c, r, f from x by i, a in
true { yield i; }' ':2:1: error: expected u32'
reject 'distinguish c, r, f from x by i, a in 1u { yield
true; }' ':2:1: error: expected u32'
