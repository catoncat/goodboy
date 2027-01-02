#!/bin/sh
# Paired continuation of a completed growth run. Run from the repository root.
set -eu
umask 077
export LC_ALL=C
unset GOODBOY_GUIDE GOODBOY_OMIT GOODBOY_PRIOR GOODBOY_BUDGET GOODBOY_POLICY
unset GOODBOY_BUDGET GOODBOY_POLICY
dream_abort() { echo "dream: $*" >&2; exit 2; }
[ "$#" -ge 2 ] && [ "$#" -le 3 ] && [ -d "$1" ] && [ -d "$2" ] && [ -w "$2" ] ||
    dream_abort "usage: $0 GROWTH_DIRECTORY EMPTY_DIRECTORY [GOODBOY]"
growth=$(cd "$1" && pwd -P)
out=$(cd "$2" && pwd -P)
[ -z "$(ls -A "$out")" ] || dream_abort "destination must be empty"
gb=${3:-build/goodboy}
[ -x "$gb" ] || dream_abort "cannot execute $gb"
seeddb=$growth/memory/100/grow.db
[ -f "$seeddb" ] && [ -x "$growth/bin/judge" ] && [ -x "$growth/bin/exams" ] ||
    dream_abort "missing growth snapshot, judge, or exams"
mem=$out/memory
mkdir -p "$mem" "$out/bin" "$out/verified" "$out/source/train" "$out/source/exam" "$out/cases/exam"
cp "$growth/bin/judge" "$growth/bin/exams" "$out/bin/"
for tool in imagine outside; do
    cc -std=c11 -O2 "tests/native43/$tool.c" -o "$out/bin/$tool"
done
for bank in awake replay dream; do
    mkdir "$mem/$bank"
    cp "$seeddb" "$mem/$bank/grow.db"
done
chmod 400 "$mem/awake/grow.db"
chmod 600 "$mem/replay/grow.db" "$mem/dream/grow.db"
: > "$out/stream"
header=phase,snapshot,mode,id,result,prefix,attempts,distinct,cpu_us,active,db_bytes,program_bytes,counterexample
echo "$header" > "$out/train.csv"
echo "$header" > "$out/exam.csv"
echo snapshot,mode,id,build > "$out/verified/index.csv"

dream_cases() {
    data=$out/cases/$1/$id
    case "$1" in
        replay) cp "$growth/cases/$id.txt" "$data.txt" ;;
        dream) "$out/bin/imagine" "$seeddb" "$((71291 + id))" > "$data.txt" ;;
        exam) "$out/bin/$2" "$id" "$((849221 + id))" > "$data.txt" ;;
    esac
    awk -v p="$data" '
        NF!=3 || $1 !~ /^-?[0-9]+$/ || $2 !~ /^-?[0-9]+$/ || $3 !~ /^-?[0-9]+$/ {exit 1}
        NR<=12 {print $0 > (p ".sample")}
        {print $1 > (p ".in"); print $2 > (p ".in"); print $3 > (p ".expected")}
        END {if(NR!=128) exit 1}
    ' "$data.txt" || dream_abort "invalid cases for $id"
}
dream_verify() {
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
    cmp "$data.expected" "$actual" || dream_abort "compiled output mismatch for $tag"
    echo "$snap,$mode,$id,$key" >> "$out/verified/index.csv"
}
dream_trial() {
    tag=$snap-$mode-$id
    src=$out/source/$phase/$tag.boy
    dbbytes=$(wc -c < "$db")
    case "$mode" in
        extra) GOODBOY_BUDGET=48000 "$gb" induce grow "$db" "$src" ;;
        method) GOODBOY_POLICY="$out/policy" "$gb" induce grow "$db" "$src" ;;
        *) "$gb" induce grow "$db" "$src" ;;
    esac < "$data.sample" > "$out/answer"
    {
        IFS=" " read -r prefix attempts distinct cpu active extra || dream_abort "missing answer for $tag"
        tail=
        if IFS= read -r tail || [ -n "$tail" ]; then dream_abort "multiple answers for $tag"; fi
    } < "$out/answer"
    [ -n "$prefix" ] && [ -z "$extra" ] || dream_abort "invalid answer for $tag"
    for field in "$attempts" "$distinct" "$cpu" "$active"; do
        case "$field" in ""|*[!0-9]*) dream_abort "invalid counter for $tag" ;; esac
    done
    sourcebytes=0
    if [ -f "$src" ]; then sourcebytes=$(wc -c < "$src"); fi
    result=none
    counter=
    if [ "$prefix" != "?" ]; then
        [ -s "$src" ] || dream_abort "missing source for $tag"
        if verdict=$("$out/bin/judge" "$prefix" < "$data.txt"); then
            [ "$verdict" = ok ] || dream_abort "invalid verdict for $tag"
            result=pass
            if [ "$phase" = exam ]; then dream_verify; fi
        else
            rc=$?
            [ "$rc" = 1 ] || dream_abort "judge status $rc for $tag"
            result=wrong
            counter=$verdict
        fi
    fi
    printf '%s,%d,%s,%d,%s,%s,%s,%s,%s,%s,%d,%d,%s\n' \
        "$phase" "$snap" "$mode" "$id" "$result" "$prefix" "$attempts" "$distinct" \
        "$cpu" "$active" "$dbbytes" "$sourcebytes" "$counter" >> "$out/$phase.csv"
}

phase=train
for mode in replay dream; do
    mkdir "$out/cases/$mode"
    db=$mem/$mode/grow.db
    id=1
    while [ "$id" -le 64 ]; do
        snap=$((99 + id))
        dream_cases "$mode"
        dream_trial
        if [ "$result" = pass ]; then
            "$gb" absorb grow "$db" "$prefix" < "$data.txt" > "$db.next"
            mv "$db.next" "$db"
            if [ "$mode" = dream ]; then
                printf '%s\n' "$prefix" >> "$out/stream"
                cat "$data.sample" >> "$out/stream"
            fi
        fi
        id=$((id+1))
    done
    chmod 400 "$db"
done
"$gb" dream < "$out/stream" > "$out/policy"
chmod 400 "$out/policy"

phase=exam
for suite in exams outside; do
    case "$suite" in
        exams) id=101; last=116 ;;
        outside) id=201; last=212 ;;
    esac
    while [ "$id" -le "$last" ]; do
        dream_cases exam "$suite"
        for mode in awake extra replay dream method; do
            case "$mode" in
                awake|extra) snap=100; db=$mem/awake/grow.db ;;
                replay) snap=164; db=$mem/replay/grow.db ;;
                dream|method) snap=164; db=$mem/dream/grow.db ;;
            esac
            dream_trial
        done
        id=$((id+1))
    done
done
rm "$out/answer"
cat > "$out/README.md" <<'GUIDE'
# Extra practice and policy transfer

Run `sh tests/native43/dream.sh GROWTH_DIR "$(mktemp -d)" build/goodboy`. Both branches start from the grow library after task 100. Replay uses tasks 1–64. Dream generates independent practice from the original task-100 snapshot with seed 71291 + index. The solver sees 12 rows and the judge checks 128. Only passes update the branch. The stream contains each accepted generated prefix and its first 12 rows. Run `goodboy dream < stream | cmp - policy` to check the policy.

In `train.csv` and `exam.csv`, snapshot counts all previous attempts, including failures. A pass requires all 128 rows. A wrong answer records the first failing row, x, y, prediction and target. None indicates no prefix. The engine reports search CPU in microseconds. Exam IDs 101–116 and 201–212 use seed 849221 + ID without updates. Awake uses the initial library, extra adds `GOODBOY_BUDGET=48000`, replay uses the replay library, dream uses generated practice and method adds `GOODBOY_POLICY` pointing to the policy. All other runs clear both variables.

Inputs, targets and samples are under `cases/replay`, `cases/dream` and `cases/exam`. Run `bin/judge "$prefix" < cases/exam/ID.txt` to repeat a judgment. Sources are under `source/PHASE/SNAPSHOT-MODE-ID.boy`. Successful cases must compile and execute. The log in `verified/index.csv` records reuse after byte comparison. Check the final output with `cmp cases/exam/ID.expected verified/SNAPSHOT-MODE-ID.actual`.
GUIDE
