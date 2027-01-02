#!/bin/sh
# Verify source-to-method-to-executable, including the verdict on bad methods.
set -eu
gb=build/goodboy
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-inquiry.XXXXXXXX")
trap 'rm -r "$d"' EXIT
lib=stdlib/methods
src=tests/discovery/inquiry
spec=examples/rotations.boy
for m in branch vote; do
    "$gb" build "$d/result" --method="$lib/$m.boy" --limit=2 "$spec"
    printf '0 0\n2 1\n' | "$d/result" > "$d/actual"
    test "$(wc -l < "$d/actual")" -eq 2
done
cat > "$d/invalid.boy" <<'BOY'
fn propose(r:Relation) -> [u32] {
    each i in len(r.mask) { r.mask[i] = -1; }
    return new u32[r.rows];
}
BOY
cp "$d/result" "$d/original"
status=0
"$gb" build "$d/result" --method="$d/invalid.boy" "$spec" 2>"$d/log" || status=$?
test "$status" = 3
grep -q 'conflict 3 histories' "$d/log"
cmp "$d/result" "$d/original"
printf '0\n' > "$d/partial"
for bad in --labels="$d/partial" --method="$d/missing"; do
    status=0
    "$gb" check "$bad" "$spec" 2>"$d/log" || status=$?
    test "$status" = 2
done
cat > "$d/wide.boy" <<'BOY'
early x in 0..1
late y in 0..1
answer z in 10..73
given x != y
accept z == 73
BOY
"$gb" observe "$d/wide.boy" > "$d/observed"
printf '2\n2\n64\n-1\n-9223372036854775808\n-9223372036854775808\n-1\n' > "$d/expected"
cmp "$d/observed" "$d/expected"
"$gb" check --method="$lib/branch.boy" --limit=1 "$d/wide.boy"
"$gb" check --method="$lib/vote.boy" --limit=1 "$d/wide.boy"
sh "$src/build.sh" "$d"
"$gb" observe "$spec" examples/fare.boy > "$d/data"
"$d/experiment" < "$d/data" > "$d/ledger"
grep -q '^2,' "$d/ledger"
"$d/compare" < "$d/data" > "$d/control"
grep -q '^2,' "$d/control"
for name in retest learned; do
    "$d/experiment" "$name" < "$d/data" > "$d/answer"
    "$gb" check --labels="$d/answer" "$spec"
done
echo 'Typed methods, repeated trials and independent replay passed'
cat > "$d/names.boy" <<'BOY'
fn show(x:u32) -> str { return ::show(x % 10u); }
fn parse(s:str) -> int { return 1; }
fn len(a:[u32]) -> u32 { return 1u; }
fn propose(r:Relation) -> [u32] {
    let labels = new u32[r.rows];
    each i in r.rows { labels[i] = i; }
    return labels;
}
BOY
"$gb" check --method="$d/names.boy" --explain "$spec" 2>"$d/log"
grep -q 'symbols 12;' "$d/log"
echo 'fn propose(r:Relation) -> [int] { return r.mask; }' > "$d/wrong.boy"
if "$gb" check --method="$d/wrong.boy" "$spec" 2>"$d/log"; then exit 1; fi
grep -Fq 'expected [u32], got [int]' "$d/log"
echo 'fn propose(r:Relation) -> [u32] { panic("ran prematurely"); return new u32[0u]; }' > "$d/stop.boy"
for option in --sender --limit=-1 --limit=9000; do
    if "$gb" check --method="$d/stop.boy" "$option" "$spec" 2>"$d/log"; then exit 1; fi
    if grep -q 'ran prematurely' "$d/log"; then exit 1; fi
done
