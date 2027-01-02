#!/bin/sh
# Repeat the original hiddenA/B test in an isolated kit. Never pipe a program
# into cmp: an abnormal exit after apparently correct output must fail too.
set -eu
umask 077
export LC_ALL=C
if [ "$#" -ne 3 ]; then
    echo "usage: $0 NEWDIR KIT first|second|third|current" >&2
    exit 2
fi
case "$3" in first|second) old=yes;; third|current) old=no;; *) exit 2;; esac
mkdir "$1"
d=$(cd "$1" && pwd -P)
kit=$(cd "$2" && pwd -P)
export TMPDIR="$d"
cd "$kit"
awk 'BEGIN {
    srand(2027)
    print ""
    a="0123456789-?"
    for(i=1;i<=12;i++) for(j=1;j<=12;j++)
        for(k=1;k<=12;k++) for(l=1;l<=12;l++)
            print substr(a,i,1) substr(a,j,1) substr(a,k,1) substr(a,l,1)
    for(i=0;i<90;i++) {
        for(j=0;j<43+i%23;j++) printf "%s",substr("0123456789--??",int(rand()*14)+1,1)
        print ""
    }
}' >"$d/hidden.in"
awk 'END { if (NR!=20827) exit 1 }' "$d/hidden.in"
for name in hiddenA hiddenB; do
    src=tests/native43/$name
    stem=$d/$name
    "${CC:-cc}" -std=c11 -O2 "$src.c" -o "$stem.ref"
    "$stem.ref" <"$d/hidden.in" >"$stem.expected"
    build/goodboy release "$stem.batch" --history=batch "$src.boy"
    "$stem.batch" <"$d/hidden.in" >"$stem.batch.out"
    cmp "$stem.expected" "$stem.batch.out"
    echo "$3 $name batch checked"
    if build/goodboy release "$stem.native" "$src.boy" 2>"$stem.trace"; then
        "$stem.native" <"$d/hidden.in" >"$stem.native.out"
        cmp "$stem.expected" "$stem.native.out"
        if [ "$old" = yes ] && [ "$name" = hiddenB ]; then
            echo "$3 hiddenB unexpectedly compiled" >&2
            exit 1
        fi
        echo "$3 $name native checked"
    else
        status=$?
        if [ "$old" = yes ] && [ "$name" = hiddenB ] && [ "$status" -eq 1 ] &&
            grep -Fqx "$src.boy:14:9: error: cannot prove 'maximum' over a future-dependent body" "$stem.trace"; then
            echo "$3 $name native refused as expected"
        else
            cat "$stem.trace" >&2
            exit "$status"
        fi
    fi
done
wc -l "$d/hidden.in" "$d/hiddenA.expected" "$d/hiddenB.expected"
