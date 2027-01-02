#!/bin/sh
# Use a new directory. Keep the timing records but never compare clocks for equality.
set -eu
umask 077
[ "$#" -eq 1 ] || { echo 'Pass a new output directory' >&2; exit 2; }
mkdir "$1"
d=$(cd "$1" && pwd -P)
e=evidence/cert43
t=tests/cert43
for name in freeze judge challenge second; do shasum -a 256 -c "$e/$name.sha256"; done
for a in AA AB AC; do (cd "$e/$a" && shasum -a 256 -c freeze.sha256); done
make -s -j1 questions questions-fast
python3 -B "$t/refine.py" | cmp - "$t/ask.boy"
python3 -B "$t/rule.py" "$d/preaudit"
for f in audit.csv twins.json; do cmp "$e/preaudit/$f" "$d/preaudit/$f"; done
for a in v1 v2; do build/goodboy release "$d/$a" "$e/$a.boy"; done
python3 -B "$t/pilot.py" "$d/pilot.csv" "$d/v1"
sed -e 's/for m in range(4):/for m in (4,5):/' -e 's/for b in (24,16,12,8,0):/for b in (0,4,8):/' "$t/pilot.py" > "$d/pilot2.py"
PYTHONPATH="$PWD/$t" python3 -B "$d/pilot2.py" "$d/pilot2.csv" "$d/v2"
python3 -B "$t/stress.py" "$d/stress.csv" build/goodboy-question
for f in pilot.csv pilot2.csv stress.csv; do cmp "$d/$f" "$e/$f"; done
python3 -B "$t/judge.py" "$d/final" build/goodboy-question
for f in exam.txt routes.csv scores.csv example.json; do cmp "$d/final/$f" "$e/final/$f"; done
python3 -B "$t/challenge.py" "$d/rare" build/goodboy-question
for f in summary.csv cutoffs.csv; do cmp "$d/rare/$f" "$e/rare/$f"; done
python3 -B "$t/rollout.py" "$d/refine" build/goodboy-ask
cmp "$d/refine/scores.csv" "$e/refine/scores.csv"
python3 -B "$t/confirm.py" "$d/confirmation" build/goodboy-ask build/goodboy-instrument
for f in verified.csv scores.csv; do cmp "$d/confirmation/$f" "$e/confirmation/$f"; done
python3 -B - "$d" "$e" <<'PY'
from pathlib import Path
import gzip,sys
for name in ['rare','refine','confirmation']:
    a,b=(gzip.decompress((Path(p)/name/'traces.csv.gz').read_bytes()) for p in sys.argv[1:])
    assert a==b,name
print('Identical discovery traces, independent verdicts, interventions and standalone example')
PY
python3 -B "$t/inspect_results.py" | cmp - "$e/diagnostics.txt"
