#!/bin/sh
# Run from the repository root after make kit. Only private files are produced.
set -eu
build=$PWD/build
lab=$PWD/tools/refine43
tool=$lab/goodboy
ferry=$PWD/examples/action_ferry.boy
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-reflect-smoke.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"
card="$d/active memory"
plan="$d/route file.boy"
active=940925991599219900990099009900
printf '%s\r\n' "$active" > "$card"
printf '%s\n' 939915990099009900990099009900 > "$d/old"
expect() {
    expected=$1; shift
    actual=0
    "$@" > "$d/output" 2> "$d/errors" || actual=$?
    if [ "$actual" -ne "$expected" ]; then
        cat "$d/output" "$d/errors" >&2
        echo "expected $expected, got $actual: $*" >&2
        exit 1
    fi
}
output() {
    printf '%s\n' "$@" > "$d/expected"
    cmp "$d/expected" "$d/output"
}
invalid() {
    expect 1 "$tool" plan --memory "$d/bad" "$plan" "$ferry" -- 10
    grep -q 'invalid search memory' "$d/errors"
    test ! -e "$plan" && test ! -L "$plan" || exit 1
}
# A hidden branch still has to be valid. Check all four terminal slots, too.
for word in 949915210099009900990099009900 949915206599009900990099009900 \
    949915990099000000990099009900 949915990099009900992099009900 \
    949915990099009900990099269900 949915990099009900990099009920
do
    printf '%s\n' "$word" > "$d/bad"
    invalid
done
for tail in '\n\n' '\r' '\000' '\377' '\nsecond line'; do
    printf '%s%b' "$active" "$tail" > "$d/bad"
    invalid
done
printf '9409259915992199009900990099\0000' > "$d/bad"
invalid
echo '94: invalid features, thresholds, leaves and malformed bytes rejected'

# Compile a diagnostic with the same support files as the public driver.
# Only constant test code is appended. The public --memory path is exercised
# separately below, including loading the record with a CRLF terminator.
diagnostic() {
    "$build/goodboy-cc" --experience-shape "$build/action.boy" "$1" > "$d/entry.boy"
    echo 'fn ap_real(c:ap_Context,a:u32) -> u32 { return a; }' >> "$d/entry.boy"
    cat >> "$d/entry.boy"
    "$build/goodboy" build "$d/probe" "$build/action.boy" "$build/experience.boy" \
        "$lab/features.boy" "$lab/select.boy" "$d/entry.boy" "$1"
}
diagnostic "$ferry" <<BOY
fn main() {
    let c=ap_new(problem());
    let root=ap_initial(c);
    let cheap=ap_consult(c,root,"940002991509259900990099009900");
    if cheap!=15u || c.count[0u].inspected!=0u { panic("unused branch paid for a probe"); }
    let selected=ap_consult(c,root,"$active");
    print(show(selected)+" "+show(c.count[0u].inspected)+" "+show(c.count[0u].misses));
}
BOY
# Feature 9 is 32 with four legal state/action pairs and 21 with six.
expect 0 "$d/probe" 9
output '21 8 8'
expect 0 "$d/probe" 10
output '15 8 8'
expect 0 "$tool" controller --memory "$card" "$d/live" "$ferry"
expect 3 "$d/live" 8 </dev/null
test ! -s "$d/output"
expect 2 "$d/live" 9 </dev/null
output 'ask tide'
printf 'unknown\n' | expect 2 "$d/live" 9
output 'ask tide'
printf 'rising\n' | expect 0 "$d/live" 9
output 'ask tide' 'do east' done
expect 0 "$d/live" 10 </dev/null
output 'do depot' done
expect 0 "$tool" controller --memory "$d/old" "$d/old-live" "$ferry"
printf 'falling\n' | expect 0 "$d/old-live" 9
output 'ask tide' 'do west' done
echo '94: active choices 21/15, probe accounting, live decisions, input errors and 93 delegation passed'

expect 3 "$tool" plan --memory "$card" "$plan" "$ferry" -- 8
test ! -e "$plan"
expect 0 "$tool" plan --memory "$card" "$plan" "$ferry" -- 9
expect 2 "$tool" plan --memory "$card" "$plan" "$ferry" -- 10
expect 0 "$tool" release "$d/standalone" "$plan"
printf 'falling\n' | expect 0 "$d/standalone"
output 'ask tide' 'do west' done
printf 'rising\n' | expect 0 "$d/standalone"
output 'ask tide' 'do east' done
echo '94: refusal without output, no overwrite and standalone plan passed'

# Feature 9 selects graph method 21. Three idle buttons plus two branching
# moves exhaust the graph budget. A fresh reference search can still win on
# action zero. When it is disabled, both attempts must return unknown.
cat > "$d/tree.boy" <<'BOY'
struct State { x:u32 }
fn initial(i:u32) -> State { return State(1u); }
fn problem() -> Problem { return Problem(1u,6u,15u); }
fn label(a:u32) -> str { return show(a); }
fn goal(s:State) -> bool { return s.x==0u; }
fn step(s:State,a:u32) -> Move {
    if a==0u && arg(0u)=="shortcut" { return act(State(0u),1u); }
    if a<4u { return act(s,1u); }
    return act(State(s.x*2u+(a-4u)),1u);
}
BOY
diagnostic "$d/tree.boy" <<BOY
fn main() -> int { return ap_fresh(true,"$active"); }
BOY
expect 4 "$d/probe" shortcut </dev/null
test ! -s "$d/output"
expect 0 "$tool" controller --memory "$card" "$d/recover" "$d/tree.boy"
expect 0 "$d/recover" shortcut </dev/null
output 'do 0' done
expect 4 "$d/recover" blocked </dev/null
test ! -s "$d/output"
echo '94: real graph exhaustion, fresh recovery and unresolved case passed'
