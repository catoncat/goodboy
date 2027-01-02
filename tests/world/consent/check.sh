#!/bin/sh
set -eu
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-consent.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
for name in archive links; do
    build/goodboy build "$tmp/$name" "tests/world/consent/$name.boy"
    "$tmp/$name"
done

source_case() {
    cat > "$tmp/test.boy" <<END
world Lab(2u) { shared stock; private allow; ledger fee; signal light; }
belief Guess for light keep 1u { stock[target] }
intent Send for each $1 priority 1u { $2 }
fn main() {}
END
}
reject() {
    if build/goodboy check "$tmp/test.boy" 2>"$tmp/error"; then
        cat "$tmp/test.boy" >&2
        exit 1
    fi
    grep -Fq "$1" "$tmp/error" || { cat "$tmp/error" >&2; exit 1; }
}
bad() {
    source_case 'near 1u' "seek 1u limit 2u { $1 }"
    reject "$2"
}

step='Copy: target.stock -> stock worth 1u;'
bad "grant Missing: true; $step" "unknown step 'Missing' in grant"
bad "grant Copy: true; grant Copy: false; $step" 'duplicate grant'
bad "grant Copy: false; $step Raid: target.stock -> stock worth 2u;" 'partner step needs a grant'
bad "grant Copy: self != target; Copy: -> stock worth 1u;" 'grant requires a partner step'
bad "$step grant Copy: true;" 'declare grants before steps'
bad "grant Copy: allow[target] == 1u; $step" 'private field requires self'
bad "grant Copy: allow[1u] == 1u; $step" 'private field requires self'
bad "grant Copy: allow[self]; $step" 'expected bool, got u32'
bad "grant Copy: light[self] > 0u; $step" 'hidden signal requires a probe'
bad "grant Copy: Guess == 2u; $step" 'a projected step cannot use a belief'
bad "grant Copy: allow[self] = 1u; $step" "expected ';'"
bad "grant Copy: read(); $step" 'unknown world field'
bad 'grant Copy: true; Copy: target.allow -> stock worth 1u;' 'private field requires self'
bad 'grant Copy: true; Copy: target.fee -> stock worth 1u;' 'does not balance ledger'
source_case '' "seek 1u limit 1u { grant Copy: true; $step }"
reject 'a partner step requires a neighborhood'
source_case 'near 1u' "before 2u { seek 1u limit 1u { grant Copy: true; Local: -> stock worth 1u; } } seek 1u limit 1u { $step }"
reject "unknown step 'Copy' in grant"

# No new reserved word, grantless steps keep their standing permissions.
source_case 'near 1u' 'seek 1u limit 1u { grant when true: target.stock -> stock worth 1u; }'
build/goodboy check "$tmp/test.boy"

# Grants use no step slots. Both lists are bounded independently.
grants='' steps='' i=0
while [ "$i" -lt 64 ]; do
    grants="$grants grant S$i: allow[self] == 1u;"
    steps="$steps S$i: target.stock -> stock worth 1u;"
    i=$((i+1))
done
source_case 'near 1u' "seek 8u limit 1000000u { $grants $steps }"
build/goodboy check "$tmp/test.boy"
bad "$grants grant More: true; $steps" 'too many grants in seek'
bad "$grants $steps More: -> stock worth 1u;" 'too many steps in seek'
echo 'Grant scope, guard restrictions, legacy syntax and 64/65 boundaries passed'
