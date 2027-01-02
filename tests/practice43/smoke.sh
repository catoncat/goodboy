#!/bin/sh
# Run from the repository or unpacked kit root. No Python or model required.
set -eu
g=${GOODBOY:-"$PWD/build/goodboy"}
contrast=tests/practice43/contrast/model.boy
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-practice.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"
mkdir "$d/space in path"
p="$d/space in path"
expect() {
    want=$1; shift
    got=0
    "$@" >"$d/stdout" 2>"$d/stderr" || got=$?
    if [ "$got" -ne "$want" ]; then
        cat "$d/stdout" "$d/stderr" >&2
        echo "Expected exit $want, got $got for $*" >&2
        exit 1
    fi
}

# The two teachers see both orders of the same two replies. They differ only
# in which corridor is blocked. The recipient below has entirely new actions.
"$g" practice --size "$p/make lessons" "$contrast"
"$g" practice --size --report "$p/show trials" "$contrast"
"$p/show trials" 7 1 1 > "$p/report"
test "$(wc -l < "$p/report")" -eq 21
grep -q '^0 65 ' "$p/report"
grep -q '^20 65 ' "$p/report"
for f in 1 2; do
    "$p/make lessons" 7 "$f" 0 > "$p/lessons"
    "$p/make lessons" 7 "$f" 1 >> "$p/lessons"
    "$g" remember < "$p/lessons" > "$p/memory $f"
    test "$(wc -c < "$p/memory $f")" -eq 31
    grep -Eq '^91[0-9]{28}$' "$p/memory $f"
done
if cmp -s "$p/memory 1" "$p/memory 2"; then
    echo 'Counterfactual training produced identical decisions' >&2; exit 1
fi
echo 'practice, report, learning from opposite outcomes passed'

# Two equally informative probes and two equally good fills per colour.
# The first probe and the lower fill for each reply must win every tie.
cat > "$p/state part.boy" <<'BOY'
struct State { id:u32, done:bool, huge:bool }
fn problem() -> Problem {
    if argc()!=2u { panic("expected deadline and shop name"); }
    if arg(0u)=="huge" { return Problem(1u,2u,14u); }
    return Problem(2u,6u,u32(parse(arg(0u))));
}
fn initial(i:u32) -> State { return State(i+1u,false,arg(0u)=="huge"); }
fn goal(s:State) -> bool { return s.done; }
BOY
cat > "$p/shop [2].boy" <<'BOY'
fn label(a:u32) -> str {
    if a==0u { return "inspect "+arg(1u); }
    if a==1u { return "substitute"; }
    return "fill "+show(a);
}
fn step(s:State,a:u32) -> Move {
    if s.huge { return act(State(2u*s.id+a,false,true),1u); }
    if a<2u {
        if s.id==1u { return observe(s,1u,"red lane"); }
        return observe(s,2u,"blue lane");
    }
    if a/2u==s.id { return act(State(s.id,true,false),1u); }
    return blocked(s);
}
BOY
set -- "$p/state part.boy" "$p/shop [2].boy"
shop='shop * 2'
mem="$p/memory 1"
out="$p/user file"
printf 'preserve me\n' > "$out"
expect 2 "$g" practice "$out" "$@"
expect 2 "$g" plan --memory "$mem" "$out" "$@" -- 3 "$shop"
expect 2 "$g" controller --memory "$mem" "$out" "$@"
test "$(cat "$out")" = 'preserve me'

"$g" practice --size "$p/learn shop" "$@"
"$p/learn shop" 3 "$shop" > "$p/shop lesson"
grep -q '^91 2 6 3 ' "$p/shop lesson"
"$g" plan "$p/plain.boy" "$@" -- 3 "$shop"
"$g" plan --memory "$mem" "$p/using memory.boy" "$@" -- 3 "$shop"
cmp "$p/plain.boy" "$p/using memory.boy"
"$g" release "$p/fixed" "$p/using memory.boy"
printf '%s\r\n' "$(cat "$p/memory 2")" > "$p/crlf"
"$g" controller --memory "$p/crlf" "$p/live" "$@"
# Neither artefact may reopen the memory or the training data at run time.
mv "$mem" "$p/set aside"
rm "$p/crlf" "$p/memory 2" "$p/lessons"
check_shop() {
    printf 'red lane\n' | expect 0 "$@"
    test "$(cat "$d/stdout")" = "$(printf 'ask inspect shop * 2\ndo fill 2\ndone')"
    printf 'blue lane\r\n' | expect 0 "$@"
    test "$(cat "$d/stdout")" = "$(printf 'ask inspect shop * 2\ndo fill 4\ndone')"
    expect 2 "$@" </dev/null
    test "$(cat "$d/stdout")" = 'ask inspect shop * 2'
    printf 'unknown\n' | expect 2 "$@"
    test "$(cat "$d/stdout")" = 'ask inspect shop * 2'
}
check_shop "$p/fixed"
check_shop "$p/live" 3 "$shop"
mv "$p/set aside" "$mem"

# The current default counts graph construction and provides 25 choices.
"$g" practice "$p/current" "$@"
"$p/current" 3 "$shop" > "$p/current lesson"
"$g" remember < "$p/current lesson" > "$p/current.mem"
grep -Eq '^93[0-9]{28}$' "$p/current.mem"
"$g" controller --memory "$p/current.mem" "$p/current live" "$@"
"$g" plan --memory "$p/current.mem" "$p/current.boy" "$@" -- 3 "$shop"
cmp "$p/plain.boy" "$p/current.boy"
check_shop "$p/current live" 3 "$shop"
"$g" practice --report "$p/current report" "$@"
"$p/current report" 3 "$shop" > "$p/report"
test "$(wc -l < "$p/report")" -eq 26
grep -q '^25 1 ' "$p/report"
{ cat "$p/shop lesson"; cat "$p/current lesson"; } | expect 2 "$g" remember
test ! -s "$d/stdout"
echo 'current memory, 26 runs, and mixed-course rejection passed'
echo 'split files, quoted paths, no overwrite, unchanged actions, ties, EOF and unknown reply passed'

expect 3 "$g" plan --memory "$mem" "$p/bad" "$@" -- 2 "$shop"
test ! -e "$p/bad"
expect 3 "$p/live" 2 "$shop" </dev/null
test ! -s "$d/stdout"
expect 4 "$g" plan --memory "$mem" "$p/bad" "$@" -- huge "$shop"
test ! -e "$p/bad"
expect 4 "$p/live" huge "$shop" </dev/null
test ! -s "$d/stdout"
expect 4 "$p/learn shop" huge "$shop"
test ! -s "$d/stdout"
printf '%s\n' 'fn extra() { print("effect"); }' > "$p/extra.boy"
expect 1 "$g" practice "$p/bad" "$@" "$p/extra.boy"
test ! -e "$p/bad"
expect 1 "$g" controller --memory "$mem" "$p/bad" "$@" "$p/extra.boy"
test ! -e "$p/bad"
echo 'infeasibility, exhaustion and rule restrictions passed'

# Check hidden slots too. None of this data may become source code.
for bad in '' 91 939900990099009900990099009926 919921990099009900990099009900 919900990099009900990099009920 910065990099009900990099009900 \
    91990099009900990099009900990x '91");print("not a rule");'; do
    printf '%s\n' "$bad" > "$p/data"
    expect 1 "$g" plan --memory "$p/data" "$p/bad" "$@" -- 3 "$shop"
    test ! -e "$p/bad"
done
cat "$mem" "$mem" > "$p/data"
expect 1 "$g" controller --memory "$p/data" "$p/bad" "$@"
test ! -e "$p/bad"

# Decimal lessons do not inherit the scanner's modulo-2^32 arithmetic.
zeros='0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0'
for prefix in '91 2 2 7 0 2 -1' '91 2 2 7 0 2 10000002' '91 65 2 7 0 2 0' \
    '4294967387 2 2 7 0 2 0' '91 4294967298 2 7 0 2 0' '91 2 2 7 0 2 4294967296'; do
    printf '%s %s\n' "$prefix" "$zeros" | expect 2 "$g" remember
    test ! -s "$d/stdout"
done
expect 2 "$g" remember </dev/null
test ! -s "$d/stdout"
{ cat "$p/shop lesson"; printf '91 2 6\n'; } | expect 2 "$g" remember
test ! -s "$d/stdout"
echo 'corrupt memories, overflows, empty and truncated lessons rejected'

# A reordered search reaches capacity before a small refutation. The fallback
# must give the original answer without leaking partial output.
printf '919900990099009900990099009900\n' > "$p/strong"
w=tests/practice43/exhaustion.boy
"$g" practice --size --report "$p/limit-test" "$w"
"$p/limit-test" > "$p/raw"
grep -q '^0 66 ' "$p/raw"
grep -q '^20 65 ' "$p/raw"
expect 3 "$g" plan --memory "$p/strong" "$p/no.boy" "$w"
test ! -e "$p/no.boy"
"$g" controller --memory "$p/strong" "$p/limit-live" "$w"
expect 3 "$p/limit-live" </dev/null
test ! -s "$d/stdout"
echo 'bounded retry recovers a lost refutation'


# A fully charged graph can overrun capacity on a problem the old search solves.
printf '939921992199219921992199219921\n' > "$p/graph"
w=tests/practice43/witness_success.boy
"$g" plan --memory "$p/graph" "$p/rescued.boy" "$w"
"$g" controller --memory "$p/graph" "$p/rescued" "$w"
expect 0 "$p/rescued" </dev/null
test "$(cat "$d/stdout")" = "$(printf 'do 2\ndone')"
expect 0 "$g" run "$p/rescued.boy" </dev/null
test "$(cat "$d/stdout")" = "$(printf 'do 2\ndone')"
echo 'bounded retry also recovers a valid action sequence'
