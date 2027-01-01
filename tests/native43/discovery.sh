#!/bin/sh
# Runs from the kit root with no Python tooling.
set -eu
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-inference.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
g=build/goodboy
case_test() {
    casefile="examples/$1.boy"
    "$g" check --explain "$casefile" 2>"$tmp/explain"
    grep -q "$2" "$tmp/explain"
    "$g" release "$tmp/app" "$casefile"
    "$g" build "$tmp/source" --discovery=source "$casefile"
    "$tmp/app" > "$tmp/out"
    "$tmp/source" > "$tmp/ref"
    printf '%s\n' "$3" > "$tmp/expected"
    cmp "$tmp/out" "$tmp/expected"
    cmp "$tmp/out" "$tmp/ref"
}
case_test cartons 'install verified expression' '0
2
22
22'
grep -q 'refute units=2 predicted=2 actual=1' "$tmp/explain"
grep -q 'verified 257/257' "$tmp/explain"
case_test labels 'install search split verified=964/964' '2
15
22'
case_test settlement 'install search stride verified=744/744' '11
17
101
95'
grep -q 'reject split' "$tmp/explain"
grep -q 'error=14 step=2' "$tmp/explain"
"$g" release "$tmp/events" --explain examples/event_charges.boy 2>"$tmp/stream"
grep -q 'refute \[0,2,3\]' "$tmp/stream"
grep -q 'verified 64/64 tuples, 2 weighted states' "$tmp/stream"
printf '023-13\n' | "$tmp/events" > "$tmp/out"
printf '0\n0\n0\n7\n0\n0\n7\n' > "$tmp/expected"
cmp "$tmp/out" "$tmp/expected"
cat > "$tmp/missing.boy" <<'BOY'
discover fn probe(x:u32)->u32 over (5u) { first y in 4u { y >= x } }
fn main() {}
BOY
if "$g" check "$tmp/missing.boy" 2>"$tmp/error"; then exit 1; fi
grep -q 'first has no solution.*x=4' "$tmp/error"
echo 'ok  inferred formula, split, stride, counterexample, weighted state and undo'
