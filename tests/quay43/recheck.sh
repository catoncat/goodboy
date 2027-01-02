#!/bin/sh
# No network and no running model. All generated products stay in scratch space.
set -eu
cd "$(dirname "$0")/../.."
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-quay.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
unset PYTHONOPTIMIZE
r=evidence/quay43
q=tests/quay43
t=tools/quay43
for h in "$r/freeze.sha256" "$r/return.sha256"; do
    if command -v sha256sum >/dev/null 2>&1; then sha256sum -c "$h"; else shasum -a 256 -c "$h"; fi
done
build/goodboy release "$d/quay" --explain examples/counter.boy examples/route.boy examples/quay.boy
python3 -B "$q/checks.py" "$d/quay" > "$d/checks"
cmp "$r/checks.txt" "$d/checks"
cat "$d/checks"
python3 -B "$q/letters.py" "$d/quay" > "$d/results"
cmp "$r/results.txt" "$d/results"
cat "$d/results"
python3 -B "$q/memory/lesson.py" > "$d/lesson"
cmp "$q/memory/lesson.txt" "$d/lesson"
python3 -B "$q/return.py" "$d/quay" > "$d/return"
cmp "$r/return.txt" "$d/return"
cat "$d/return"
python3 -B "$t/verify.py"
python3 -B "$t/replay.py" "$d/quay" "$d/harbor.html"
cmp "$r/harbor.html" "$d/harbor.html"
echo 'Offline evidence, lesson and interactive replay matched.'
