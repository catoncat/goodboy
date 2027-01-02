#!/bin/sh
set -eu
out=$1
mkdir "$out"
export GOODBOY_SEARCH=$PWD/build/goodboy-cards
build/goodboy derive "$out/energy.boy" 28 1 tests/learn43/energy.boy 2>"$out/energy.log"
grep -q 'checked 3249 points' "$out/energy.log"
printf 'application,id,verified\n' > "$out/status.csv"
for name in first second; do
    for id in 1 2 3 4 5 6; do
        if build/goodboy derive "$out/$name-$id.boy" 28 "$id" "tests/native43/apps/$name.boy" 2>"$out/$name-$id.log"; then
            status=pass
        else
            grep -q 'no verified expression' "$out/$name-$id.log"
            test ! -f "$out/$name-$id.boy"
            status=none
        fi
        printf '%s,%d,%s\n' "$name" "$id" "$status" >> "$out/status.csv"
    done
done
