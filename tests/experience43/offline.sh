#!/bin/sh
# Run the frozen experiment using only Goodboy and a POSIX shell.
set -eu
cd "$(dirname "$0")/../.."
test -x build/goodboy || make -s -j1 kit
d=$(mktemp -d "${TMPDIR:-/tmp}/goodboy-experience.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
build/goodboy release "$d/ask" tools/experience43/questions/*.boy
"$d/ask" train 2000000 < tests/experience43/course.txt > "$d/training"
test "$(wc -l < "$d/training")" -eq 100
# No retained process state, only the learned ordering.
memory=$(tail -1 "$d/training" | cut -d' ' -f1)
printf 'Learned order %s\n' "$memory"
cat tests/experience43/exam-c.txt tests/experience43/exam-d.txt > "$d/exam"
for code in 0 "$memory"; do
    "$d/ask" "$code" 50000 < "$d/exam" > "$d/answers"
    printf 'Policy %s. First task (word, table reads, attempts, searches) ' "$code"
    head -1 "$d/answers"
    # A copy of the judge's answers is only given to this separate check.
    paste "$d/answers" tests/experience43/verified.txt |
        awk 'NF!=5 || ($1!="?" && $1!=$5) || $2>50000 {exit 1}
             $1!="?" {verified++}
             END {if(NR!=58)exit 1; print verified " of " NR " independently verified"}'
done
