#!/bin/sh
# Prefer the earlier snapshot. Keep the working compiler and evidence untouched.
set -eu
cd "$(dirname "$0")/../.."
root=$PWD
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-transfer.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
case "${1:-}" in ''|--all) ;; *) echo "usage: sh tests/transfer43/recheck.sh [--all]" >&2; exit 2 ;; esac
kit="$d/kit"
out="$d/run"
mkdir "$kit" "$out"
s=tests/transfer43
ref=evidence/transfer43
bundle=dist/goodboy-0.4.3-offline-lab.tar.gz
if [ ! -e "$bundle" ] && [ ! -L "$bundle" ]; then bundle=; fi
python3 -B - "$bundle" "$ref" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
def check(file, want):
    if sha256(file.read_bytes()).hexdigest() != want:
        raise SystemExit('File changed: '+str(file))
if sys.argv[1]:
    check(Path(sys.argv[1]),'9e6c2881e1dfb60ba0c07bae2d11721945eb8fa93f68be84f7dccadcea606cd3')
for line in (Path(sys.argv[2])/'SOURCES.sha256').read_text().splitlines():
    h,p = line.split()
    if p.endswith('.in'):
        check(Path(p),h)
PY
if [ -n "$bundle" ]; then
    tar -xzf "$bundle" --strip-components 1 -C "$kit"
else
    sh tests/experience43/source-kit.sh "$kit"
fi
python3 -B - "$kit" "$ref" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
kit,ref = map(Path,sys.argv[1:])
for line in (ref/'FROZEN.sha256').read_text().splitlines():
    h,rel = line.split()
    p = (kit / rel) if '/experience43/' in rel else Path(rel)
    if sha256(p.read_bytes()).hexdigest() != h:
        raise SystemExit('File changed: '+str(p))
PY
(cd "$kit" && make -s -j1 kit && build/goodboy release "$d/ask" tools/experience43/questions/*.boy)
python3 -B "$s/transfer.py" solve "$out" --kit "$kit" --binary "$d/ask"
python3 -B - "$ref" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
for line in (Path(sys.argv[1])/'SOURCES.sha256').read_text().splitlines():
    h,p = line.split()
    if sha256(Path(p).read_bytes()).hexdigest() != h:
        raise SystemExit('Source data changed: '+p)
PY
python3 -B "$s/transfer.py" verify "$out"
for name in predictions.csv coverage.csv maps.csv training.txt; do cmp "$out/$name" "$ref/$name"; done
# Summary has a machine-dependent time in its last column.
cut -d, -f1-14 "$out/summary.csv" > "$d/got"
cut -d, -f1-14 "$ref/summary.csv" > "$d/want"
cmp "$d/got" "$d/want"
echo 'Frozen answers, coverage and non-timing metrics match the archive.'
if test "${1:-}" = --all; then
    python3 -B "$s/controls.py" "$d/ask" "$out"
    python3 -B "$s/trace.py" "$root" "$out" > "$d/trace.log"
    python3 -B "$s/make_replay.py" "$root" "$out"
    for name in order families nulls; do
        python3 -B "$s/$name.py" "$kit" "$out"
    done
    for name in controls.csv unresolved.csv trace.txt order.csv families.csv nulls.csv replay.html; do
        cmp "$out/$name" "$ref/$name"
    done
    echo 'Ablations, probes and counterexamples match the archive.'
fi
