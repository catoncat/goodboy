#!/bin/sh
# Run from repository root. Keep the course and exams in separate processes.
set -eu
umask 077
export LC_ALL=C
unset GOODBOY_GUIDE GOODBOY_OMIT GOODBOY_PRIOR GOODBOY_BUDGET GOODBOY_POLICY
growth_abort() { echo "growth: $*" >&2; exit 2; }
[ "$#" -ge 1 ] && [ "$#" -le 2 ] && [ -d "$1" ] && [ -w "$1" ] ||
    growth_abort "usage: $0 EMPTY_DIRECTORY [GOODBOY]"
out=$(cd "$1" && pwd -P)
[ -z "$(ls -A "$out")" ] || growth_abort "destination must be empty"
gb=${2:-build/goodboy}
[ -x "$gb" ] || growth_abort "cannot execute $gb"
mem=$out/memory
live=$mem/live
mkdir -p "$out/bin" "$out/cases" "$out/source/train" "$out/source/exam" "$out/verified" "$live"
for tool in course exams judge; do
    cc -std=c11 -O2 "tests/native43/$tool.c" -o "$out/bin/$tool"
done
for bank in grow whole open; do : > "$live/$bank.db"; done
: > "$mem/empty.db"
chmod 400 "$mem/empty.db"
header=phase,snapshot,mode,id,result,prefix,attempts,distinct,cpu_us,active,db_bytes,program_bytes,counterexample
echo "$header" > "$out/train.csv"
echo "$header" > "$out/exam.csv"
echo snapshot,mode,id,build > "$out/verified/index.csv"

growth_freeze() {
    mkdir "$mem/$1"
    cp "$live/"*.db "$mem/$1/"
    chmod 400 "$mem/$1/"*.db
}
growth_cases() {
    data=$out/cases/$id
    "$out/bin/$1" "$id" "$((849221 + id))" > "$data.txt"
    awk -v p="$data" '
        NF!=3 || $1 !~ /^-?[0-9]+$/ || $2 !~ /^-?[0-9]+$/ || $3 !~ /^-?[0-9]+$/ {exit 1}
        NR<=12 {print $0 > (p ".sample")}
        {print $1 > (p ".in"); print $2 > (p ".in"); print $3 > (p ".expected")}
        END {if(NR!=128) exit 1}
    ' "$data.txt" || growth_abort "invalid cases for $id"
}
growth_verify() {
    # A checksum only narrows the candidates. Confirm identical source bytes.
    set -- $(cksum < "$src")
    key=$1-$2
    while [ -f "$out/verified/$key.boy" ] && ! cmp -s "$src" "$out/verified/$key.boy"; do
        key=$key-x
    done
    exe=$out/verified/$key
    if [ ! -f "$exe.boy" ]; then
        cp "$src" "$exe.boy"
        "$gb" build "$exe" "$src"
    fi
    actual=$out/verified/$tag.actual
    "$exe" < "$data.in" > "$actual"
    cmp "$data.expected" "$actual" || growth_abort "compiled output mismatch for $tag"
    echo "$snap,$mode,$id,$key" >> "$out/verified/index.csv"
}
growth_trial() {
    tag=$snap-$mode-$id
    src=$out/source/$phase/$tag.boy
    dbbytes=$(wc -c < "$db")
    "$gb" induce "$mode" "$db" "$src" < "$data.sample" > "$out/answer"
    {
        IFS=" " read -r prefix attempts distinct cpu active extra || growth_abort "missing answer for $tag"
        tail=
        if IFS= read -r tail || [ -n "$tail" ]; then growth_abort "multiple answers for $tag"; fi
    } < "$out/answer"
    [ -n "$prefix" ] && [ -z "$extra" ] || growth_abort "invalid answer for $tag"
    for field in "$attempts" "$distinct" "$cpu" "$active"; do
        case "$field" in ""|*[!0-9]*) growth_abort "invalid counter for $tag" ;; esac
    done
    sourcebytes=0
    if [ -f "$src" ]; then sourcebytes=$(wc -c < "$src"); fi
    result=none
    counter=
    if [ "$prefix" != "?" ]; then
        [ -s "$src" ] || growth_abort "missing source for $tag"
        if verdict=$("$out/bin/judge" "$prefix" < "$data.txt"); then
            [ "$verdict" = ok ] || growth_abort "invalid verdict for $tag"
            result=pass
            if [ "$phase" = exam ]; then growth_verify; fi
        else
            rc=$?
            [ "$rc" = 1 ] || growth_abort "judge status $rc for $tag"
            result=wrong
            counter=$verdict
        fi
    fi
    printf '%s,%d,%s,%d,%s,%s,%s,%s,%s,%s,%d,%d,%s\n' \
        "$phase" "$snap" "$mode" "$id" "$result" "$prefix" "$attempts" "$distinct" \
        "$cpu" "$active" "$dbbytes" "$sourcebytes" "$counter" >> "$out/$phase.csv"
}

growth_freeze 0
phase=train
mode=grow
db=$live/grow.db
id=1
while [ "$id" -le 100 ]; do
    snap=$((id-1))
    growth_cases course
    growth_trial
    if [ "$result" = pass ]; then
        for bank in grow whole open; do
            "$gb" absorb "$bank" "$live/$bank.db" "$prefix" < "$data.txt" > "$live/$bank.next"
            mv "$live/$bank.next" "$live/$bank.db"
        done
    fi
    case "$id" in 10|50|100) growth_freeze "$id" ;; esac
    id=$((id+1))
done

# No exam target is generated until all snapshots are frozen.
phase=exam
id=101
while [ "$id" -le 116 ]; do
    growth_cases exams
    for snap in 0 10 50 100; do
        for mode in fixed cache whole open grow plain; do
            case "$mode" in
                fixed) db=$mem/empty.db ;;
                cache|whole) db=$mem/$snap/whole.db ;;
                open) db=$mem/$snap/open.db ;;
                grow|plain) db=$mem/$snap/grow.db ;;
            esac
            growth_trial
        done
    done
    id=$((id+1))
done
rm "$out/answer"
cat > "$out/README.md" <<'GUIDE'
# Reproducing the cross-task evaluation

Run `sh tests/native43/growth.sh "$(mktemp -d)" build/goodboy` from the repository root. See `train.csv` and `exam.csv`. The solver receives 12 examples per call. The independent judge uses all 128 in `cases/ID.txt` with seed 849221 + ID. Check a candidate with `bin/judge "$prefix" < cases/ID.txt`. A pass requires every row. A wrong answer records the first failing row, x, y, prediction and target. `none` means no candidate.

Training runs grow in task order. Only verified solutions update the three memories. Snapshots cover 0, 10, 50 and 100 prior tasks. The 16 × 4 × 6 exam calls are read-only. Fixed uses an empty library, cache and whole use whole, open uses open, grow and plain use grow. The fields `cpu_us`, `db_bytes` and `program_bytes` measure search CPU time, initial library size and generated source size respectively.

Sources are named `source/PHASE/SNAPSHOT-MODE-ID.boy`. The compilation log is `verified/index.csv`. Only identical source bytes can reuse an executable. Each run reads the alternating x and y values in `cases/ID.in`. Compare the result with `cmp cases/ID.expected verified/SNAPSHOT-MODE-ID.actual`. Missing output, compile errors and mismatches stop the evaluation.
GUIDE
