#!/bin/sh
# End-to-end verification via the public driver. Only requires a built kit,
# the native C toolchain, and POSIX utilities. No network, Python or model.
set -eu
cd "$(dirname "$0")/../.."
g=$PWD/build/goodboy
d=$(mktemp -d "${TMPDIR:-/tmp}/action-test.XXXXXXXX")
trap 'rm -rf "$d"' EXIT
trap 'exit 1' HUP INT TERM
expect_status() {
    expected=$1; shift
    got=0
    "$@" >"$d/log" 2>"$d/err" || got=$?
    if [ "$got" -ne "$expected" ]; then
        cat "$d/log" "$d/err" >&2
        echo "expected status $expected got $got: $*" >&2; exit 1
    fi
}
fail_plan() {
    code=$1; shift
    expect_status "$code" "$g" plan "$d/bad.boy" "$@"
    test ! -e "$d/bad.boy"
}
f=examples/action_ferry.boy
"$g" plan "$d/by tide.boy" "$f" -- 9
"$g" release "$d/ferry" "$d/by tide.boy"
test "$(printf 'rising\n' | "$d/ferry")" = "$(printf 'ask tide\ndo east\ndone')"
test "$(printf 'falling\r\n' | "$d/ferry")" = "$(printf 'ask tide\ndo west\ndone')"
expect_status 2 "$d/ferry" </dev/null
test "$(cat "$d/log")" = "ask tide"
printf 'stale\n' | expect_status 2 "$d/ferry"
test "$(cat "$d/log")" = "ask tide"
"$g" plan "$d/end.boy" "$f" -- 10
test "$("$g" run "$d/end.boy" </dev/null)" = "$(printf 'do depot\ndone')"
fail_plan 3 "$f" -- 8
grep -q 'no guaranteed plan' "$d/err"
expect_status 2 "$g" plan "$d/end.boy" "$f" -- 9
grep -q 'do depot' "$d/end.boy"
"$g" plan "$d/repair.boy" examples/action_repair.boy
test "$("$g" run "$d/repair.boy" </dev/null)" = "$(printf 'do set 59\ndone')"
echo 'ferry and instrument products passed'

# A repeated observation cannot distinguish hidden worlds. Mixed ask/do
# signatures cannot be used as an observation. Nor can a hidden clock.
cat > "$d/hidden.boy" <<'BOY'
struct State { world:u32, finished:bool }
fn initial(i:u32) -> State { return State(i,false); }
fn goal(s:State) -> bool { return s.finished; }
fn problem() -> Problem { return Problem(2u,5u,4u); }
fn label(a:u32) -> str { return show(a); }
fn step(s:State,a:u32) -> Move {
    if a==0u { return observe(s,1u,"same"); }
    if a==1u { return act(s,1u+s.world); }
    if a==2u {
        if s.world==0u { return act(s,1u); }
        return observe(s,1u,"private");
    }
    if a==3u+s.world { return act(State(s.world,true),1u); }
    return blocked(s);
}
BOY
fail_plan 3 "$d/hidden.boy"

# Merging indistinguishable histories that reached the same state must
# preserve the SMALLER remaining time. Both initial orderings are tried.
cat > "$d/merge.boy" <<'BOY'
struct State { x:u32 }
fn initial(i:u32) -> State { return State(i^u32(parse(arg(0u)))); }
fn goal(s:State) -> bool { return s.x==3u; }
fn problem() -> Problem { return Problem(2u,1u,2u); }
fn label(a:u32) -> str { return "go"; }
fn step(s:State,a:u32) -> Move {
    if s.x==2u { return act(State(3u),1u); }
    return act(State(2u),1u+s.x);
}
BOY
fail_plan 3 "$d/merge.boy" -- 0
fail_plan 3 "$d/merge.boy" -- 1

# Multi-file rules. Hidden states collide in the hash (low 32 bits), and
# labels and replies must survive quotation and native code generation.
cat > "$d/a 1.boy" <<'BOY'
struct State { x:int, name:str, ok:bool }
fn initial(i:u32) -> State { return State(int(i)*4294967296,"同",false); }
fn goal(s:State) -> bool { return s.ok; }
fn problem() -> Problem { return Problem(2u,3u,2u); }
BOY
cat > "$d/b 2.boy" <<'BOY'
fn label(a:u32) -> str {
    if a==0u { return "符号"; }
    if a==1u { return "a"+chr(34u); }
    return chr(92u)+"b";
}
fn step(s:State,a:u32) -> Move {
    if a==0u {
        if s.x==0 { return observe(s,1u,chr(34u)); }
        return observe(s,1u,chr(92u));
    }
    if (a==1u)==(s.x==0) { return act(State(s.x,s.name,true),1u); }
    return blocked(s);
}
BOY
"$g" plan "$d/quote.boy" "$d/a 1.boy" "$d/b 2.boy"
"$g" release "$d/quote" "$d/quote.boy"
test "$(printf '"\n' | "$d/quote")" = "$(printf 'ask 符号\ndo a"\ndone')"
test "$(printf '\134\n' | "$d/quote")" = "$(printf 'ask 符号\ndo \134b\ndone')"
echo 'visibility, merging, collisions, quoting and multi-file rules passed'

cat > "$d/state.boy" <<'BOY'
struct State { alias:[u32] }
BOY
fail_plan 1 "$d/state.boy"
grep -q 'State fields' "$d/err"
printf '%s\n' 'fn effect() { print("leak"); }' > "$d/effect.boy"
fail_plan 1 "$d/effect.boy" "$f" -- 9
grep -q 'not allowed' "$d/err"
cat > "$d/bounds.boy" <<'BOY'
struct State { x:u32 }
fn problem() -> Problem { return Problem(1u,2u,u32(parse(arg(0u)))); }
fn initial(i:u32) -> State { return State(1u); }
fn goal(s:State) -> bool { return s.x==u32(parse(arg(1u))); }
fn label(a:u32) -> str { return show(a); }
fn step(s:State,a:u32) -> Move { return act(State(s.x*2u+a),1u); }
BOY
fail_plan 4 "$d/bounds.boy" -- 14 0
grep -q 'result unknown' "$d/err"
fail_plan 2 "$d/bounds.boy" -- 65 0
"$g" plan "$d/already.boy" "$d/bounds.boy" -- 0 1
test "$("$g" run "$d/already.boy" </dev/null)" = "done"
echo 'invalid models, exhaustion and zero-time goal passed'

# Reading any of 64 possible first replies cannot duplicate the next 63 steps.
"$g" plan "$d/merged.boy" tests/action43/converge.boy
test "$(grep -c 'read_line' "$d/merged.boy")" -eq 64
"$g" release "$d/merged" "$d/merged.boy"
for first in 0 27 63; do
    { echo "$first"; awk 'BEGIN {for(i=1;i<64;i++) print 0}'; } | expect_status 0 "$d/merged"
    test "$(grep -c '^ask a$' "$d/log")" -eq 64
    test "$(tail -1 "$d/log")" = done
done
printf '64\n' | expect_status 2 "$d/merged"
test "$(cat "$d/log")" = 'ask a'
echo "64 converging replies, 64 reads, $(wc -c < "$d/merged.boy" | tr -d ' ') source bytes"
