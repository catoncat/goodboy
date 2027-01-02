#!/bin/sh
set -eu
src=tests/discovery/trees
lib=stdlib/methods/trees
m=$src/edges
gb=build/goodboy
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-edges.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
for task in "$src/festival.boy" "$src/ferries.boy" "$src/trails.boy" "$m/parking.boy" "$m/studios.boy"; do
    echo "Testing $task"
    "$gb" release "$d/train" "$lib/net.boy" "$m/probe.boy" "$m/learn.boy" "$m/fold.boy" "$m/emit.boy" "$task"
    status=0
    "$d/train" > "$d/program.boy" || status=$?
    grep '^//' "$d/program.boy"
    case "$task" in
        "$m/parking.boy"|"$m/studios.boy")
            test "$status" = 3
            grep -q '^// Conflicting local outputs$' "$d/program.boy"
            "$gb" release "$d/pair" "$lib/net.boy" "$m/ambiguity.boy" "$task"
            "$d/pair"
            continue ;;
        *) test "$status" = 0 ;;
    esac
    "$gb" release "$d/test" "$lib/net.boy" "$m/fold.boy" "$d/program.boy" "$src/draw.boy" "$m/compare.boy" "$task"
    "$d/test" > "$d/results"
    cat "$d/results"
    case "$task" in
        "$src/festival.boy") grep -q '^No erasure 12 states, 129/256 exact$' "$d/results" ;;
        *) grep -q '^No erasure 19 states, 224/256 exact$' "$d/results" ;;
    esac
    if [ "$task" = "$src/festival.boy" ]; then
        cmp "$d/program.boy" "$m/festival_model.boy"
        "$gb" release "$d/rival" "$lib/net.boy" "$m/fold.boy" "$d/program.boy" "$m/probe.boy" "$m/rival.boy" "$task"
        "$d/rival" > "$d/rival.out"
        cat "$d/rival.out"
        grep -q 'matched 480/480' "$d/rival.out"
        grep -q 'Learned 3, rival 4, price 3' "$d/rival.out"
    fi
done
