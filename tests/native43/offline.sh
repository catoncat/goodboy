#!/bin/sh
# Usage: sh tests/native43/offline.sh /path/to/goodboy-VERSION.tar.gz
# Run on a trusted source release. Every compiler and program is built afresh.
set -eu
if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then
    echo "usage: sh tests/native43/offline.sh SOURCE.tar.gz" >&2
    exit 2
fi
archive=$1
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-offline.XXXXXXXX")
tmp=$(cd "$tmp" && pwd -P)
trap 'rm -r "$tmp"' 0
trap 'exit 1' HUP INT TERM
mkdir "$tmp/bin" "$tmp/unpack" "$tmp/work"

# Keep the host toolchain without inheriting the caller's entire PATH.
# The compiler driver may invoke the assembler and linker by name.
PATH=/usr/bin:/bin:$PATH
for tool in sh make cc as ld cp chmod mkdir touch mv rm mktemp dirname tar gzip cat cmp wc grep head tail sed basename awk diff; do
    path=$(command -v "$tool") || { echo "missing tool: $tool" >&2; exit 1; }
    ln -s "$path" "$tmp/bin/$tool"
done
if command -v xcrun >/dev/null 2>&1; then
    ln -s "$(command -v xcrun)" "$tmp/bin/xcrun"
fi
unset MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKEFILES CFLAGS CPPFLAGS LIBFLAGS PYTHON PYTHONPATH
export PATH="$tmp/bin" TMPDIR="$tmp/work" CC=cc LC_ALL=C
if command -v python >/dev/null 2>&1 || command -v python3 >/dev/null 2>&1; then
    echo "unexpected Python on test PATH" >&2
    exit 1
fi
tar -xzf "$archive" -C "$tmp/unpack"
set -- "$tmp"/unpack/goodboy-*
if [ "$#" -ne 1 ] || [ ! -f "$1/compiler/frontend.c" ] || [ -e "$1/build" ]; then
    echo "expected one unbuilt Goodboy source kit" >&2
    exit 1
fi
cd "$1"
make -s -j1 kit
printf 'Built %s with no python or python3 on PATH\n' "$(build/goodboy --version)"
sh tests/practice43/smoke.sh
sh tests/practice43/demo.sh
sh tests/practice43/challenge.sh evidence/practice43/final/course.mem \
    tests/practice43/final/final2/model.boy 4 7 12 local > "$tmp/challenge"
grep -q '^first switch after 2 disabled actions' "$tmp/challenge"
grep -q 'method=21 .*worst-asks=4' "$tmp/challenge"
grep -q 'method=15 .*worst-asks=4' "$tmp/challenge"
echo 'ok  counterfactual action count and both original searches'

# The same edits exercise four observations, empty undo, a blank history
# and a final history without a trailing newline. Expected answers are fixed
# independently of both compiler modes.
printf '34?8?-?9\n--?\n\n132?-?1' > "$tmp/input"
verify() {
    name=$1
    expected=$2
    shift 2
    build/goodboy release "$tmp/app" "$@"
    "$tmp/app" < "$tmp/input" > "$tmp/actual"
    printf '%b\n' "$expected" > "$tmp/expected"
    cmp "$tmp/expected" "$tmp/actual" || { echo "wrong output: $name" >&2; exit 1; }
    printf 'ok  %s\n' "$name"
}
parcels='15\n78\n15\n85\n0\n0\n0\n16\n4\n12'
offers='0\n128\n0\n256\n0\n0\n0\n0\n0\n0'
peak='1\n57\n1\n86\n0\n0\n0\n6\n4\n20'
verify parcels "$parcels" examples/parcels.boy
verify explicit "$parcels" --history=source tests/native43/explicit.boy
verify hand "$parcels" tests/native43/parcel-hand.boy
verify hiddenA "$offers" tests/native43/hiddenA.boy
verify hiddenB "$peak" tests/native43/hiddenB.boy
verify hiddenB-batch "$peak" --history=batch tests/native43/hiddenB.boy
verify loops '16\n4\n12' tests/native43/loops.boy
verify append 16 tests/native43/append.boy
verify deferred ok tests/native43/deferred.boy
verify regions 0 tests/native43/regions.boy
verify batch-only 0 --history=batch tests/native43/unproved.boy

build/goodboy check --explain tests/native43/hiddenB.boy 2>"$tmp/plan"
grep -q 'strict prefix' "$tmp/plan"
reject() {
    if build/goodboy check "$@" >"$tmp/out" 2>"$tmp/diag"; then
        echo "unexpected acceptance: $*" >&2
        exit 1
    else
        test "$?" -eq 1
    fi
    grep -q 'error:' "$tmp/diag"
}
reject --history=source examples/parcels.boy
reject tests/native43/unproved.boy
sh tests/native43/language.sh ./build/goodboy
unset GOODBOY_SEARCH GOODBOY_LIBRARY GOODBOY_POLICY GOODBOY_GUIDE GOODBOY_BUDGET GOODBOY_OMIT
build/goodboy fit "$tmp/routes.boy" 28 4 tests/native43/apps/first.boy 2>"$tmp/derive.log"
grep -q 'checked 3249 points' "$tmp/derive.log"
printf '%s\n' -5 3 6 -2 | build/goodboy run "$tmp/routes.boy" > "$tmp/actual"
printf '8\n10\n' > "$tmp/expected"
cmp "$tmp/expected" "$tmp/actual"
if printf '29\n0\n' | build/goodboy run "$tmp/routes.boy" >"$tmp/out" 2>"$tmp/err"; then
    echo 'compiled candidate accepted an input outside its proof domain' >&2
    exit 1
fi
grep -q 'outside checked domain' "$tmp/err"
echo 'ok  inferred route charge, exhaustive grid and domain guard'
build/goodboy fit "$tmp/mid.boy" 28 1 tests/native43/apps/second.boy 2>"$tmp/mid.log"
grep -q 'band 1 1 0 2, checked 3249 points' "$tmp/mid.log"
printf '%s\n' -2 1 -3 -2 2 3 | build/goodboy run "$tmp/mid.boy" > "$tmp/mid.out"
printf '%s\n' -1 -3 2 > "$tmp/mid.expected"
cmp "$tmp/mid.expected" "$tmp/mid.out"
echo 'ok  inferred floor including negative odd sums'
# The discovery path must survive unpacking, a fresh build and a restart.
# Feed only the first twelve observations downstream at inference time.
j=0
while [ "$j" -lt 128 ]; do
    x=$((j % 11 - 4))
    y=$((j * 3 % 7 - 5))
    printf '%s %s %s\n' "$x" "$y" "$((x + y))" >> "$tmp/lesson"
    if [ "$j" -lt 12 ]; then
        printf '%s %s %s\n' "$x" "$y" "$((x + y))" >> "$tmp/observations"
    fi
    j=$((j + 1))
done
build/goodboy study rank - "$tmp/rank" < "$tmp/lesson" > "$tmp/studied"
test "$(wc -c < "$tmp/rank")" -eq 42
build/goodboy study merge - "$tmp/merge" < "$tmp/lesson" > "$tmp/studied"
build/goodboy questions "$tmp/merge" > "$tmp/points"
build/goodboy reflect "$tmp/rank" "$tmp/learned-plan" active > "$tmp/proofs"
grep -q ',reuse,' "$tmp/proofs"
grep -q ',reject,' "$tmp/proofs"
build/goodboy infer "$tmp/learned-plan" "$tmp/inferred.boy" < "$tmp/observations" > "$tmp/found"
printf '%s\n' 24 -9 -17 2 | build/goodboy run "$tmp/inferred.boy" > "$tmp/answers"
printf '15\n-15\n' > "$tmp/expected"
cmp "$tmp/expected" "$tmp/answers"
GOODBOY_BUDGET=4 build/goodboy infer "$tmp/learned-plan" "$tmp/no.boy" < "$tmp/observations" > "$tmp/stopped"
grep -q '^? 4 ' "$tmp/stopped"
test ! -f "$tmp/no.boy"
if build/goodboy study rank - "$tmp/rank" < "$tmp/lesson" > "$tmp/out" 2>"$tmp/err"; then
    echo 'overwrote a snapshot' >&2
    exit 1
fi
echo 'ok  study, reflection, saved plan, generated program, budget and fresh-path checks'
# The unbounded example must be able to withdraw even a long-standing
# constant prediction. Each setting appears once, so one exceptional reply
# gives a deterministic function for which every switch matters.
build/goodboy release "$tmp/inquire" examples/inquire.boy
{
    printf '?\n'
    i=1
    while [ "$i" -le 256 ]; do
        if [ "$i" -eq 97 ]; then printf '1\n'; else printf '0\n'; fi
        i=$((i + 1))
    done
} | "$tmp/inquire" verify > "$tmp/interaction"
test "$(grep -c '^= 1 00* project=0 min=0 ' "$tmp/interaction")" -eq 3
grep -q '^= verified 0*10* min=8 break=97/[0-9]*/0/1$' "$tmp/interaction"
echo 'ok  provisional constant, first contradiction and eight necessary switches'
sh tests/native43/discovery.sh
printf 'grace\n+\n' | sh tools/town.sh > "$tmp/quay" 2> "$tmp/choices"
grep -q '^books 30 0 0 10 10 10$' "$tmp/quay"
grep -q '^shelter 1$' "$tmp/quay"
grep -q '^books 30 5 5 1 0 0$' "$tmp/quay"
echo 'ok  reopened accounts, new law and resident action'
sh tests/discovery/inquiry/check.sh
make -s -j1 inquiry > "$tmp/study"
echo "ok  generated trials and counterexample study without Python"
make -s -j1 invent-extended > "$tmp/controllers"
echo "ok  controller, sensor, pruning and transfer without Python"
sh tests/world/native.sh > "$tmp/world"
echo "ok  worlds, persistent intents and evidence without Python"
make -s -j1 derive > "$tmp/derive"
echo "ok  derived actions, contextual exchange and tree synthesis without Python"
printf 'Offline source-kit tests passed\n'
