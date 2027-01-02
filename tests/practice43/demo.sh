#!/bin/sh
# A short offline demonstration. Run from the source kit or repository root.
set -eu
g=${GOODBOY:-"$PWD/build/goodboy"}
dir=${g%/*}
t=tests/practice43
e=evidence/practice43/final
model="$t/final/final2/model.boy"
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-recall.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"
# Only old practice data enters the learner. No display task or answer here.
# Old slide exercises occupy lines 28 through 36. Delete just that family.
{ head -n 27 "$e/course.txt"; tail -n +37 "$e/course.txt"; } > "$d/minus"
"$g" remember < "$d/minus" > "$d/minus.mem"
head -n 435 "$e/course.txt" > "$d/before"
"$g" remember < "$d/before" > "$d/early.mem"
"$g" remember < "$e/course.txt" > "$d/late.mem"
cmp "$d/late.mem" "$e/course.mem"
for m in "$d/early.mem" "$d/minus.mem" "$e/fixed.mem" "$d/late.mem"; do
    "$g" emit --read-experience "$m" >> "$d/cards"
done
compare() {
    name=$1
    rules=$2
    shift 2
    "$dir/goodboy-cc" --experience-shape "$dir/action.boy" "$rules" > "$d/shape.boy"
    "$g" release "$d/$name" "$dir/action.boy" "$dir/experience.boy" "$d/shape.boy" "$rules" "$t/demo.boy"
    "$d/$name" "$@" < "$d/cards" > "$d/results"
    echo "$name  $*"
    echo 'lessons        method    worst asks    checks    expansions    rule calls'
    {
        for stage in 435 no-slides fixed-553 553; do
            read -r method asks checks expanded steps rest
            if [ "$asks" -eq 65 ]; then asks=infeasible; fi
            printf '%-13s %7s %13s %9s %13s %13s\n' "$stage" "$method" "$asks" "$checks" "$expanded" "$steps"
        done
    } < "$d/results"
}
set -- 4 7 12 local
compare screens "$model" "$@"
"$g" controller --memory "$d/late.mem" "$d/displays" "$model"
# Two independent starting permutations. The controller sees replies alone.
for lamps in NNNN NYNY; do
    echo "replies  0  1  $lamps"
    printf '0\n1\n%s\n' "$lamps" | "$d/displays" "$@"
done
# Counterexample. A simple one-world refutation beats building a graph.
compare cutter "$t/final/final4/model.boy" 8 11 6 2
