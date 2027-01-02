#!/bin/sh
# Use a private output folder. The two external oracles only see executables.
set -eu
d=$1
src=tests/discovery/inquiry
gb=build/goodboy
sh "$src/build.sh" "$d"
for suite in first second; do
    set -- "$src/$suite/"*.boy
    "$gb" observe "$@" > "$d/$suite.in"
    "$d/experiment" < "$d/$suite.in" > "$d/$suite.csv"
    "$d/compare" < "$d/$suite.in" > "$d/$suite-branch.csv"
    for mode in greedy native vote branch learned retest; do
        target=$d/$suite-$mode
        mkdir -p "$target"
        for problem do
            name=${problem##*/}
            file=$target/${name%.boy}
            case $mode in
                greedy) "$gb" build "$file" --greedy "$problem" ;;
                native) "$gb" build "$file" "$problem" ;;
                vote|branch) "$gb" build "$file" --method="stdlib/methods/$mode.boy" "$problem" ;;
                learned|retest)
                    "$gb" observe "$problem" > "$d/case"
                    "$d/experiment" "$mode" < "$d/case" > "$d/labels"
                    "$gb" build "$file" --labels="$d/labels" "$problem" ;;
            esac
        done
        python3 -B "$src/$suite/judge.py" "$target" > "$target.log"
        cat "$target.log"
    done
done
