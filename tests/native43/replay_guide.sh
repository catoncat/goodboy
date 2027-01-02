#!/bin/sh
# Caller supplies a fresh scratch directory. Development is disjoint from exams.
set -eu
d=$1
mkdir "$d"
d=$(cd "$d" && pwd -P)
g=evidence/native43/guide
one() {
    v=$1;h=$2;timing=$3
    kit=$d/$v
    mkdir -p "$kit/cc"
    cp compiler/*.h compiler/frontend.c "$kit/cc/"
    cp "$h" "$kit/cc/guide.h"
    if [ "$timing" = early ];then
        cp "$g/initial-search.h" "$kit/cc/concept_search.h"
        cp "$g/initial-queue.h" "$kit/cc/concept_queue.h"
    fi
    cc -std=c11 -O3 "$kit/cc/frontend.c" -o "$kit/goodboy-cc"
    cp compiler/goodboy "$kit/goodboy"
    shift 3
    sh tests/native43/practice.sh "$kit/goodboy" "$kit" "$@" > "$d/$v.csv"
    cut -d, -f1-6,8 "$d/$v.csv" > "$d/observed"
    cut -d, -f1-6,8 "$g/$v.csv" > "$d/expected"
    cmp "$d/expected" "$d/observed"
    echo "$v OK"
}
one ablation "$g/first.h" early none fifo equal cosine
one first "$g/first.h" early short
one early-later "$g/later.h" early short
one late-first "$g/first.h" late short
one later "$g/later.h" late short fifo cosine equal
one trim "$g/trim.h" late short
