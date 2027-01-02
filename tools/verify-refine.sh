#!/bin/sh
# Serial replay from the repository root after make -s -j1 kit.
set -eu
r=evidence/refine43
t=tests/refine43
lab=tools/refine43
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-refine-check.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
export TMPDIR="$d"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONHASHSEED=0
unset GOODBOY GB_LAW PYTHONOPTIMIZE
py() { python3 -B "$@"; }
for file in evidence/practice43/final.sha256 "$r/frozen.sha256" "$r/second.sha256" "$r/last.sha256"; do
    shasum -a 256 -c "$file" > "$d/checks"
    echo "matched $file"
done

verify_products() {
    base=$1
    echo 'Checking independent controllers and standalone products'
    for n in 1 2 3; do
        set --
        if [ "$n" != 2 ]; then set -- --plans; fi
        py "$t/held/blind$n/judge.py" build/goodboy "$base/study/rebuild.mem" "$@"
        set --
        if [ "$n" != 3 ]; then set -- --plans; fi
        py "$t/sealed/sealed$n/judge.py" "$lab/goodboy" "$base/probe/paired.mem" "$@"
        py "$t/final/final$n/judge.py" "$lab/goodboy" "$base/renew/new.mem"
    done
}
case "${1:-}" in
    --products-only) verify_products "$r"; exit 0 ;;
    '') ;;
    *) echo 'usage: sh tools/verify-refine.sh [--products-only]' >&2; exit 2 ;;
esac

echo 'Re-solving the raw tables and inducing the deletion test'
sh "$t/teach.sh" "$d/learned" > "$d/law"
cmp "$d/learned" "$lab/deletion.law"
sh "$lab/build.sh" --exact teach "$d/teacher" tests/practice43/random.boy
py "$t/law/native.py" "$d/teacher" --save "$d/native" > "$d/native.log"
cmp "$d/native" "$lab/deletion.law"
py "$t/law/check.py" --export "$d/oracle" > "$d/independent.log"
cmp "$d/oracle" "$lab/deletion.law"
sh "$lab/build.sh" judge "$d/judge" tests/practice43/random.boy
py "$t/judge.py" "$d/judge" > "$d/trees"
cmp "$r/trees.txt" "$d/trees"
py "$t/rectangle.py" > "$d/rectangle"
cmp "$r/rectangle.txt" "$d/rectangle"
py "$t/cert.py" > "$d/cert"
cmp "$r/cert.txt" "$d/cert"
sh "$t/features/run.sh"
sh "$t/smoke.sh"

echo 'Re-solving 553 originals with both approaches and rebuilding the v93 memories'
cat > "$d/exact.sh" <<'EOF'
exec sh tools/refine43/build.sh --exact "$@"
EOF
py - "$d" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,'tests/refine43')
import collect
tmp=Path(sys.argv[1])
collect.BUILD=tmp/'exact.sh'
collect.collect(tmp/'exact')
PY
cmp "$d/exact/pairs.txt" "$r/study/exhaustive.txt"
py "$t/collect.py" "$d/study"
cmp "$d/study/pairs.txt" "$r/study/pairs.txt"
cmp "$d/study/index.tsv" "$r/study/index.tsv"
py "$t/retrain.py" "$d/study/pairs.txt" "$d/study"
for file in "$r"/study/*.mem; do cmp "$file" "$d/study/${file##*/}"; done
py "$t/reference_fit.py" "$d/study/pairs.txt" > "$d/card"
cmp "$d/card" "$r/study/rebuild.mem"
py "$t/noaction.py" --save "$d/masked" > "$d/noaction.log"
cmp "$d/masked" "$r/study/noaction.mem"
py "$t/exam.py" "$d/held" --course "$d/study" > "$d/exam"
cmp "$d/held/trials.tsv" "$r/held/trials.tsv"

echo 'Rebuilding the paid v94 memories and checking the independent physical paths'
py "$t/probe_train.py" "$d/probe"
for file in "$r"/probe/*.mem "$r/probe/pairs.txt" "$r/probe/index.tsv"; do cmp "$file" "$d/probe/${file##*/}"; done
py "$t/reference94.py" "$d/probe/pairs.txt" > "$d/card"
cmp "$d/card" "$r/probe/paired.mem"
py "$t/probe_exam.py" "$d/sealed" --course "$d/probe" > "$d/second"
cmp "$d/sealed/trials.tsv" "$r/sealed/trials.tsv"
py "$t/paths/check.py" > "$d/paths"
cmp "$t/paths/validation.log" "$d/paths"
py "$t/counter.py" > "$d/bills"
cmp "$r/counts.txt" "$d/bills"

echo 'Searching for equal-size counterexamples, then re-learning and repeating the challenge'
py "$t/siblings.py" "$d/renew" > "$d/siblings.txt"
cmp "$d/siblings.txt" "$r/siblings.txt"
sh "$t/renew.sh" "$d/renew"
for kind in new replay; do
    cmp "$d/renew/$kind.txt" "$r/renew/$kind.txt"
    cmp "$d/renew/$kind.mem" "$r/renew/$kind.mem"
    cat "$r/probe/pairs.txt" "$d/renew/$kind.txt" > "$d/combined"
    py "$t/reference94.py" "$d/combined" > "$d/card"
    cmp "$d/card" "$d/renew/$kind.mem"
done
py "$t/siblings.py" "$d/followup" "$d/renew/new.mem" > "$d/rediscover.txt"
cmp "$d/rediscover.txt" "$r/rediscover.txt"
py "$t/last.py" "$d/final" --course "$d/renew" > "$d/last"
cmp "$d/final/trials.tsv" "$r/final/trials.tsv"

verify_products "$d"
echo 'All three rounds and frozen inputs matched.'
