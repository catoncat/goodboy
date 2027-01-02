#!/bin/sh
# From the repository root: nice -n 15 sh tests/native43/reproduce.sh "$(mktemp -d)"
# The destination is deliberately retained, including unsuccessful trials.
set -eu
umask 077
export LC_ALL=C
if [ "$#" -ne 1 ]; then echo "usage: $0 NEW_OR_EMPTY_DIRECTORY" >&2; exit 2; fi
root=$(pwd -P)
archive=$root/evidence/native43
scripts=$root/tests/native43
if [ ! -d "$1" ]; then mkdir "$1"; fi
d=$(cd "$1" && pwd -P)
if [ -n "$(ls -A "$d")" ]; then echo "$d is not empty" >&2; exit 2; fi
kits=$d/kits
mkdir "$kits" "$d/tmp" "$d/blind" "$d/first" "$d/second" "$d/third"
export TMPDIR="$d/tmp"
unset GOODBOY_OBSERVATIONS GOODBOY_PROBE_GAP

# Only the compiler, runtime, build rules and selected tests are needed.
# Never share object files with the live checkout or between generations.
base() {
    mkdir -p "$1/tests/native43"
    cp -R compiler runtime stdlib Makefile "$1/"
    cp tests/checked.mk "$1/tests/"
    for name in hiddenA.c hiddenB.c hiddenA.boy hiddenB.boy channel.c opaque.c; do
        cp "tests/native43/$name" "$1/tests/native43/"
    done
}
snapshot() {
    # A second-generation file may be inherited unchanged from the first.
    # Archived overrides always win; every resulting byte is checked below.
    dest=$kits/$1 overlay=$archive/$2 manifest=$archive/$3.sha256
    while read -r hash path; do
        if [ -f "$overlay/$path" ]; then
            from=$overlay/$path
        elif [ "$1" = second ] && [ -f "$dest/$path" ] &&
             [ "$(shasum -a 256 <"$dest/$path" | awk '{print $1}')" = "$hash" ]; then
            continue
        else
            from=$root/$path
        fi
        mkdir -p "$dest/${path%/*}"
        cp "$from" "$dest/$path"
    done <"$manifest"
    (cd "$dest" && shasum -a 256 -c "$manifest") >"$d/$1-verified.log"
    echo "$1 manifest verified"
}
base "$kits/first"
snapshot first frozen freeze
cp -R "$kits/first" "$kits/second"
snapshot second second second
base "$kits/third"
snapshot third third third
# The third manifest covers the observer experiment. Use the exact same
# window oracle and hidden inputs as in generation one for the other checks.
for name in opaque.c hiddenA.c hiddenB.c hiddenA.boy hiddenB.boy; do
    cmp "$kits/first/tests/native43/$name" "$kits/third/tests/native43/$name"
done
generations="first second third"
if ! cmp -s compiler/frontend.c "$kits/third/compiler/frontend.c"; then
    base "$kits/current"
    generations="$generations current"
fi
for generation in $generations; do
    kit=$kits/$generation
    echo "building $generation"
    (cd "$kit" && make -s -j1 kit)
    case "$generation" in
        first) programs="channel opaque unknown" ;;
        second) programs="channel extra unknown" ;;
        third) programs="channel extra opaque final" ;;
        current) programs="" ;;
    esac
    for program in $programs; do
        "${CC:-cc}" -std=c11 -O2 "$kit/tests/native43/$program.c" -o "$kit/$program"
    done
    sh "$scripts/blind.sh" "$d/blind/$generation" "$kit" "$generation"
    if [ "$generation" != first ]; then
        for result in hidden.in hiddenA.expected hiddenB.expected; do
            cmp "$d/blind/first/$result" "$d/blind/$generation/$result"
        done
    fi
done

compare_trial() {
    fresh=$d/$group/$1
    old=$archive/observations/$1
    cmp "$fresh/trace" "$old/trace"
    if [ "$(cat "$fresh/status")" = refuse ]; then
        test ! -e "$old/plan" && test ! -e "$old/blind.csv" || exit 1
        return
    fi
    cmp "$fresh/plan" "$old/plan"
    cmp "$fresh/program.boy" "$old/program.boy"
    # The oracle issues new random handles on every invocation. Give roots
    # and reference snapshots separate first-seen IDs, as in the archive.
    for table in blind.csv blind-w.csv; do
        if [ ! -f "$fresh/$table" ] && [ ! -f "$old/$table" ]; then
            test "$table" = blind-w.csv || exit 1
            continue
        fi
        awk -F, 'BEGIN { OFS="," }
            NR>1 {
                if (!($1 in roots)) roots[$1]=++n
                $1=roots[$1]
                if (NF==12) {
                    if (!($4 in refs)) refs[$4]=++m
                    $4=refs[$4]
                }
            }
            { print }
        ' "$fresh/$table" >"$fresh/normalized-$table"
        cmp "$fresh/normalized-$table" "$old/$table"
    done
}
trial() {
    # name, mode, kind, train, blind, expected outcome, [gap], [compiler generation]
    case "$3" in mean|window) oracle=opaque ;; *) oracle=$3 ;; esac
    sh "$scripts/discover.sh" "$d/$group/$1" "$kits/${8:-$group}" \
        "$kits/$group/$oracle" "$3" "$4" "$5" "$2" "${7:-default}" "$6"
    compare_trial "$1"
}
group=first
trial stock auto mean 7931 9238771 pass 1
trial unseen auto unknown 814327 93249 refuse 1
trial sliding auto window 7931 9238771 refuse 1
trial gap auto mean 7931 9238771 pass 7
trial repeat auto mean 85013 231107 pass 1
for mode in reading raw curve linear space; do
    expected=pass
    if [ "$mode" = reading ]; then expected=refuse; fi
    trial "ablate-$mode" "$mode" mean 7931 9238771 "$expected" 1
done
sh "$scripts/summarize.sh" "$d/first" >"$d/first-summary.txt"

group=second
trial extra-old auto extra 39427 3925471 refuse default first
trial extra-new default extra 39427 3925471 refuse
trial extra-orbit orbit extra 39427 3925471 refuse
trial energy-new default unknown 22715 9318873 pass
trial energy-rational orbit-rational unknown 814327 93249 refuse
trial energy-short short unknown 814327 93249 mismatch
grep -qx 'initial 32 correct 354 incorrect 1694' "$d/second/energy-short/counts"

group=third
trial extra-flat flat extra 39427 3925471 refuse
trial extra-lag lag extra 39427 3925471 pass
trial extra-restore default extra 245349 873915 pass
trial sliding-all default window 7931 9238771 refuse
trial final-default default final 726901 3874519 refuse
trial final-lag lag final 726901 3874519 refuse
echo "Reproduced three generations in $d"
