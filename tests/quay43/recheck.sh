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
check_files() {
    if command -v sha256sum >/dev/null 2>&1; then sha256sum -c "$1"; else shasum -a 256 -c "$1"; fi
}
# The recorded headers identify the compiler in the original experiment.
# Replay the frozen inputs on today's compiler, even in a kit without Git.
awk '$2 !~ /^compiler\//' "$r/freeze.sha256" > "$d/inputs.sha256"
check_files "$d/inputs.sha256"
check_files "$r/return.sha256"
rev=a054b5653d97dbf558b729b2515c3d6ecf3577e7
if command -v git >/dev/null 2>&1 && git cat-file -e "$rev^{commit}" 2>/dev/null; then
    awk '$2 ~ /^compiler\//' "$r/freeze.sha256" > "$d/headers.sha256"
    mkdir "$d/compiler"
    for header in checked.h decide.h decide_plan.h statements.h; do
        git show "${rev}:compiler/$header" > "$d/compiler/$header"
    done
    echo 'Verifying the original compiler headers from Git history'
    (cd "$d" && check_files headers.sha256)
else
    echo 'Original revision unavailable. Historical compiler headers were not checked.' >&2
fi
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
sh "$q/contention.sh"
sh "$q/pickup.sh"
