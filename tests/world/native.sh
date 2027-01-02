#!/bin/sh
set -eu
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-world.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
g=build/goodboy
d=tests/world
for name in world_test world_diff; do
    "$g" release "$tmp/unit" stdlib/world.boy "$d/$name.boy"
    "$tmp/unit"
done
"$g" release "$tmp/unit" stdlib/belief.boy "$d/belief_test.boy"
"$tmp/unit"
for name in phantom renamed witness skipped lifetime; do
    "$g" release "$tmp/unit" "$d/$name.boy"
    "$tmp/unit" > "$tmp/$name"
done
cmp "$tmp/phantom" "$tmp/renamed"
grep -q '^commits 2 conflicts 0$' "$tmp/phantom"
grep -q '^commits 1$' "$tmp/skipped"
grep -q '^stale commit 1$' "$tmp/lifetime"
grep -q '^old commit 1 fresh commit 0$' "$tmp/lifetime"
grep -q '^value after prune 8$' "$tmp/lifetime"
grep -q '^errors 0 guess 0 label 0$' "$tmp/witness"
grep -q '^resets 0 retained 12 prediction 1$' "$tmp/witness"
echo 'ok  turn lifetimes, lazy observations and decision-time evidence'
reject() {
    printf '%s\n' "$1" > "$tmp/bad.boy"
    if "$g" check "$tmp/bad.boy" 2>"$tmp/error"; then
        echo "unexpectedly accepted $1" >&2
        exit 1
    fi
    grep -F "$2" "$tmp/error" >/dev/null || { cat "$tmp/error" >&2; exit 1; }
}
schema='world Lab(4u) { shared count; private own; signal secret; }'
reject "$schema intent X { when own[target] != 0u { finish; } }" 'private field requires self'
reject "$schema intent X { when true { own[target] = 1u; finish; } }" 'private field requires self'
reject "$schema intent X { when secret[self] == 1u { finish; } }" 'requires a probe'
reject "$schema belief X for secret keep 8u { own[self] }" 'public observations'
reject "$schema belief X for count keep 8u { 1u }" 'must predict a signal'
reject "$schema intent X { when true { count[self] = read_line(); finish; } }" 'unknown world field'
reject "$schema intent X { when true { count[4u] = 1u; finish; } }" 'extent exceeds'
reject "$schema intent X { when true { resume 1u after 0u; } }" 'positive delay'
reject "$schema intent X { when true { count[self] = false; finish; } }" 'expected u32'
reject "$schema intent X { when true { count[self] = 1u; } }" 'end the rule'
reject "$schema intent X for each near 0u priority 2u { when true { finish; } }" 'positive radius'
reject "world Bad(2u) { shared count = tick; }" 'only self'
reject "$schema world More(2u) { shared w; }" 'multiple world'
reject "intent Alone { when true { finish; } }" 'require a world'
reject "$schema belief Seen for secret keep 4u { target } intent X for each near 1u priority 1u { when true { probe Seen into own[self] resume 0u after 1u; } }" 'nonzero resume phase'
echo 'ok  invalid world declarations and intent effects'
"$g" release "$tmp/relay" "$d/relay.boy"
"$tmp/relay" > "$tmp/courier"
printf '%s\n' 'stamp 1 pickup 0 box2 12' 'stamp 2 pickup 1 box2 12' > "$tmp/expected"
cmp "$tmp/courier" "$tmp/expected"
cat > "$tmp/names.boy" <<'GB'
fn panic(message:str) { print("host"); }
world Meter(1u) { shared probe; shared len; shared finish; signal tone = 2u; }
intent Record for each priority 1u {
    when true {
        probe[self] = 7u;
        len[self] = 2u;
        finish[self] = probe[self] + len[self];
        finish;
    }
}
fn main() {
    let a = Meter(1u, 3u, 0u);
    if advance(a, 0u) != 1u { ::panic("record"); }
    print(show(world_now(a.world, finish(0u))));
}
GB
"$g" release "$tmp/names" "$tmp/names.boy"
test "$("$tmp/names")" = 9
sed 's/tone = 2u/tone = 3u/' "$tmp/names.boy" > "$tmp/invalid.boy"
"$g" release "$tmp/bad" "$tmp/invalid.boy"
rc=0
"$tmp/bad" > "$tmp/out" 2>&1 || rc=$?
test "$rc" = 2
grep -q 'invalid signal value' "$tmp/out"
echo 'ok  neighbor retry, field names and standard operations'
"$g" release "$tmp/scale" "$d/endurance.boy"
"$tmp/scale" 6 | grep '^windows 6 180007 60000 35000 2000 51012135000$'
"$tmp/scale" full | grep '^full 33001 1000 0 1000 34002 1876677000$'
"$g" release "$tmp/kilns" examples/kilns.boy
"$tmp/kilns"
sh "$d/replay/check.sh"

for name in hall range clip budget retry tool reserved; do
    "$g" release "$tmp/$name" "$d/seek/$name.boy"
done
"$tmp/hall"
test "$("$tmp/tool")" = '24 0 0 8
24 8 0 8'
test "$("$tmp/reserved")" = '8 4'
test "$("$tmp/retry")" = '1 1 1 1 1 1 2 0 2
1 1 1 1 1 1 2 0 2
2 1 0 0 0 0 2 1 1'
"$tmp/range"
test "$("$tmp/clip")" = '3 1 1 1 0 1 1
3 0 1 1 1 1 1
2 0
Base'
test "$("$tmp/budget")" = '2 1 1
1 0 Win'
w='world Lab(3u) { ledger gold; private box; edge link; signal hidden; }'
block="$w intent X for each near 1u priority 1u { seek 2u limit 10u {"
reject "$block Mint: -> gold worth 1u; } }" 'does not balance ledger'
reject "$block Look: target.box -> box worth 1u; } }" 'private field requires self'
reject "$block Look cost hidden[target]: -> box worth 1u; } }" 'requires a probe'
reject "$block Wait: -> box; } }" 'no terminal step'
reject "$block Buy: -> 0u box worth 1u; } }" 'quantities must be positive'
reject "$block Buy: -> 4294967296u box worth 1u; } }" 'extent exceeds'
reject "$w intent X { when true { gold[self] = 1u; finish; } }" 'ledger changes require'
reject "$w intent X { seek 1u limit 1u { See: -> link worth 1u; } }" 'requires a neighborhood'
reject 'world Lab(50000u) { edge relation; }' 'world address space exhausted'
echo 'ok  step restrictions, search budgets and diagnostics'
"$g" release "$tmp/delta" examples/delta.boy examples/delta_run.boy
"$tmp/delta" > "$tmp/ledger"
test "$(grep -c '^A ' "$tmp/ledger")" = 1697
test "$(grep -c '^T ' "$tmp/ledger")" = 96
echo 'ok  96 ticks of native exchange'
