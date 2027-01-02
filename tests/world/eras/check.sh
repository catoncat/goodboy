#!/bin/sh
set -eu
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-eras.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
host=tests/world/eras/press.boy
rules='seek 2u limit 4u {
    Cut: -> blank;
    Print: blank -> labels worth 5u;
    Foil: blank -> 2u labels worth 9u;'
rush=': blank -> 3u labels worth 12u;'
prior="$rules }"
fresh="$rules Rush$rush }"
source_intent() { echo "intent Go for each priority 1u { $1 }" > "$tmp/go.boy"; }
run_case() {
    source_intent "$2"
    build/goodboy build "$tmp/$1" "$host" "$tmp/go.boy"
    "$tmp/$1" "$1" > "$tmp/$1.out"
}
run_case prior "$prior"
run_case fresh "$fresh"
run_case switched "before 6u { $prior } $fresh"
cat "$tmp/prior.out" "$tmp/fresh.out" > "$tmp/reference"
cmp "$tmp/reference" "$tmp/switched.out"

# Tick, commits, blanks, labels, tries, clipped, first/goal, steps, reward, cost.
# On tick five only Cut commits. Rush replaces the projected Print at six.
cat > "$tmp/expected" <<'EOF'
1 1 1 0 4 1 Cut/Print 2 5 2
2 1 0 2 2 0 Foil/Foil 1 9 1
3 1 1 2 4 1 Cut/Print 2 5 2
4 1 0 4 2 0 Foil/Foil 1 9 1
5 1 1 4 4 1 Cut/Print 2 5 2
6 1 0 7 3 0 Rush/Rush 1 12 1
7 0 0 7 4 1 / 0 0 0
EOF
grep '^[0-9]' "$tmp/switched.out" > "$tmp/trace"
cmp "$tmp/expected" "$tmp/trace"

# Appending even a disabled terminal spends try three. Cut takes try four,
# so the planner never reaches Print and cannot commit the first step.
run_case gated "$rules Rush when tick >= 6u$rush }"
echo '1 0 0 0 4 1 / 0 0 0' > "$tmp/expected"
cmp "$tmp/expected" "$tmp/gated.out"

reject() {
    source_intent "$1"
    if build/goodboy check "$host" "$tmp/go.boy" 2>"$tmp/error"; then exit 1; fi
    grep -Fq "$2" "$tmp/error" || { cat "$tmp/error" >&2; exit 1; }
}
reject "before 0u { $prior } $fresh" 'positive and increasing'
reject "before 6u { $prior } before 6u { $prior } $fresh" 'positive and increasing'
reject "before 6u { $prior } before 5u { $prior } $fresh" 'positive and increasing'
reject "before 6u { $prior }" 'before needs a final seek'
echo 'ok  clipped receipts, fresh rule switch, tick guard counterexample and invalid boundaries'
