#!/bin/sh
set -eu
src=tests/discovery/invention
gb=build/goodboy
rel=stdlib/methods/relation.boy
d=$1
sh "$src/build.sh" "$d"
cat "$d/policy.boy"
cmp "$d/policy.boy" "$src/controller.boy"
"$d/invent" control > "$d/plain.boy"
sed '/^\/\/ Plain checks /d' "$d/plain.boy" | cmp - "$d/guards.boy"
grep '^// Plain checks ' "$d/plain.boy"
for alphabet in +0RS +LRS 0LRS +0LS +0LR; do
    status=0
    "$d/induce" "$alphabet" > "$d/reduced" || status=$?
    test "$status" = 1
    grep -q '^// No matching program' "$d/reduced"
done
sed '/^fn examples(/,$d' "$src/invent.boy" > "$d/interpreter.boy"
sed '/^fn main(/,$d' "$src/screen.boy" > "$d/evaluator.boy"
"$gb" release "$d/check" "$rel" "$src/verify.boy" "$d/search.boy" \
    "$d/interpreter.boy" "$d/evaluator.boy" "$src/proof.boy" tests/discovery/inquiry/oracle.boy
"$d/check"
"$gb" release "$d/screen" "$rel" "$src/verify.boy" "$src/screen.boy"
"$d/screen" 9515 6557 331
"$d/screen"
"$gb" build "$d/answer" --method="$d/method.boy" --limit=2 examples/rotations.boy
printf '0 0\n2 1\n' | "$d/answer" > "$d/check.out"
printf '0 2\n1 1\n' | cmp - "$d/check.out"
"$gb" release "$d/digits" stdlib/methods/tape.boy "$d/policy.boy" "$src/digits.boy"
"$d/digits"
