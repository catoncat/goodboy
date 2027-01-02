#!/bin/sh
# Native demonstration. Use the recorded curriculum for the larger fits.
set -eu
r=evidence/refine43
lab=tools/refine43
t=tests/refine43
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-discover.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"

echo '1. Learn when a deletion preserves the answer by solving the original rule tables.'
sh "$t/teach.sh" "$d/learned.law" > "$d/lesson"
grep -E '^(reject|fit) ' "$d/lesson"
cmp "$d/learned.law" "$lab/deletion.law"

echo '2. Packing the exhibit. Removing two unused queries leaves the plan unchanged.'
sh "$lab/build.sh" --law "$d/learned.law" explore "$d/inspect" tests/practice43/confirm/confirm3/model.boy
"$d/inspect" 2 23 reverse < "$r/study/parent.mem" > "$d/before"
grep -x 'pair 100111111 23 15 21' "$d/before"
grep -x 'before 9502 51164' "$d/before"
grep -x 'edited 10122 40978' "$d/before"
echo 'The columns show methods 15 and 21. The old policy switches to the more expensive method 21 after the edit.'
build/goodboy release "$d/rebuild" "$lab/rebuild.boy"
"$d/rebuild" < "$r/study/pairs.txt" > "$d/rebuilt"
cmp "$d/rebuilt" "$r/study/rebuild.mem"
"$d/inspect" 2 23 reverse < "$d/rebuilt" > "$d/after"
grep -x 'pair 000111111 22 15 15' "$d/after"

echo '3. Rebuild the selector from 622 recorded tasks and look for counterexamples.'
build/goodboy release "$d/fit" "$lab/fit.boy"
"$d/fit" < "$r/probe/pairs.txt" > "$d/paired"
cmp "$d/paired" "$r/probe/paired.mem"
sh "$lab/siblings.sh" "$d/attack" examples/action_ferry.boy
"$d/attack" 10 < "$d/paired" > "$d/ferry"
grep -x 'switch 0 10 0001 1' "$d/ferry"
grep -x 'view 1001 64 32 21 28 13' "$d/ferry"
grep -x 'view 0101 48 0 15 11 33' "$d/ferry"
echo 'Both plans go directly to the pickup point. The last two columns give the costs of the selected and alternative methods.'
echo '4. Retrain on this counterexample and the other 86 records. Compile a plan that receives only actual observations.'
sed -n '/^box /,$p' "$d/ferry" > "$d/live-example"
head -n 6 "$r/renew/new.txt" | cmp - "$d/live-example"
cat "$r/probe/pairs.txt" "$d/live-example" > "$d/enlarged"
tail -n +7 "$r/renew/new.txt" >> "$d/enlarged"
"$d/fit" < "$d/enlarged" > "$d/new"
cmp "$d/new" "$r/renew/new.mem"
"$lab/goodboy" plan --memory "$d/new" "$d/plan.boy" examples/action_ferry.boy -- 9
build/goodboy release "$d/run" "$d/plan.boy"
printf 'rising\n' | "$d/run" > "$d/east"
printf 'falling\n' | "$d/run" > "$d/west"
printf 'ask tide\ndo east\ndone\n' | cmp - "$d/east"
printf 'ask tide\ndo west\ndone\n' | cmp - "$d/west"
cat "$d/east" "$d/west"
echo 'For gains and regressions on unseen tasks, see evidence/refine43/README.md.'
