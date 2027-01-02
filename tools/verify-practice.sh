#!/bin/sh
# Reproduce the published comparison from source, with one compiler at a time.
# Full repository only. New measurements stay in this run's temporary directory.
set -eu
cd "$(dirname "$0")/.."
p=tests/practice43
e=evidence/practice43
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-practice-check.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"
unset PYTHONOPTIMIZE GOODBOY GOODBOY_KIT
make -s -j1 kit
make -s -j1 practice-test
sh "$p/demo.sh" > "$d/demo.txt"
cmp "$d/demo.txt" "$e/demo.txt"
echo 'Display and cutter examples reproduced.'
python3 -B "$p/effort.py" "$d/course" > "$d/learn.log"
for file in course.mem course.txt fixed.mem shuffled.mem growth.tsv; do
    cmp "$d/course/$file" "$e/final/$file"
done
echo '553 practice rows and all checkpoints reproduced.'
python3 -B "$p/final.py" "$d/exam" --course "$d/course" > "$d/results.txt"
cmp "$d/exam/trials.tsv" "$e/final/trials.tsv"
cmp "$d/results.txt" "$e/final/results.txt"
echo '106 cases across 4 held-out families, 26 cold searches per case reproduced.'
for pair in ablate:ablation permutation:permutation padding:padding clockaudit:clockaudit; do
    script=${pair%:*}
    record=${pair#*:}
    python3 -B "$p/$script.py" > "$d/$record.txt"
    cmp "$d/$record.txt" "$e/$record.txt"
done
echo 'Ablations, shuffled associations, extra buttons and original timing ledger checked.'
# Check guided outputs independently, including all responses and action ties.
memory="$d/course/course.mem"
python3 -B "$p/final/final1/judge.py" build/goodboy "$memory" --plans
python3 -B "$p/final/final2/judge.py" build/goodboy "$memory"
python3 -B "$p/final/final3/judge.py" --memory "$memory" --plans
python3 -B "$p/final/final4/judge.py" build/goodboy "$memory"
echo 'Practice verification passed.'
