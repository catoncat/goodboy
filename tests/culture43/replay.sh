#!/bin/sh
set -eu
umask 077
[ "$#" -eq 1 ] || { echo 'Pass a new output directory' >&2; exit 2; }
mkdir "$1"
d=$(cd "$1" && pwd -P)
t=tests/culture43
e=evidence/culture43
for name in freeze geometry behavior; do shasum -a 256 -c "$e/$name.sha256"; done
make -s -j1 culture
python3 -B "$t/run.py" "$d/first" build/goodboy-learner
for f in snapshots.json detail.csv pedigree.csv scores.csv held.txt; do cmp "$d/first/$f" "$e/$f"; done
python3 -B "$t/geometry.py" "$d/geometry" build/goodboy-learner
for f in detail.csv evolution.csv scores.csv held.txt; do cmp "$d/geometry/$f" "$e/geometry/$f"; done
python3 -B "$t/behavior.py" "$d/behavior-run" build/goodboy-behavior
python3 -B "$t/audit.py" "$d/behavior-run" build/goodboy-behavior
for f in held.txt outcomes.csv summary.csv training.csv transmission.jsonl causal.csv; do
    cmp "$d/behavior-run/$f" "$e/behavior-run/$f"
done
echo 'Verified inherited programs, sparse observations, interventions and independently graded outcomes'
