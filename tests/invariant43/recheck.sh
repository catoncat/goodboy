#!/bin/sh
# Reproduce in an isolated tree. Outputs are not written to the evidence.
set -eu
cd "$(dirname "$0")/../.."
case "${1:-}" in ''|--all|--demo) ;; *) echo "usage: sh tests/invariant43/recheck.sh [--demo|--all]" >&2;exit 2;;esac
t=$(mktemp -d "${TMPDIR:-/tmp}/gb-invariant-check.XXXXXXXX")
trap 'rm -r "$t"' EXIT
trap 'exit 1' HUP INT TERM
k="$t/kit";o="$t/out"
mkdir -p "$k" "$o"
lab=dist/goodboy-0.4.3-offline-lab.tar.gz
check() {
  if command -v sha256sum >/dev/null 2>&1;then sha256sum -c "$1"; else shasum -a 256 -c "$1"; fi
}
if [ -e "$lab" ] || [ -L "$lab" ]; then
  printf '%s  %s\n' 9e6c2881e1dfb60ba0c07bae2d11721945eb8fa93f68be84f7dccadcea606cd3 "$lab" > "$t/sum"
  check "$t/sum"
  tar -xzf "$lab" --strip-components 1 -C "$k"
else
  sh tests/experience43/source-kit.sh "$k"
fi
for d in tools/invariant43 tests/invariant43 evidence/invariant43;do cp -R "$d" "$k/${d%/*}/";done
mkdir -p "$k/tests/transfer43" "$k/evidence/transfer43"
cp -R tests/transfer43/google tests/transfer43/transfer.py tests/transfer43/cavecheck.py "$k/tests/transfer43/"
cp evidence/transfer43/unresolved.csv "$k/evidence/transfer43/"
cd "$k"
r=evidence/invariant43
s=tests/invariant43
for h in "$r/CORE.sha256" "$r/FROZEN.sha256" "$r/rebuild/FROZEN.sha256" "$r/session/FROZEN.sha256" "$r/INPUTS.sha256";do check "$h" > /dev/null;done
make -s -j1 kit
if [ "${1:-}" = --demo ];then sh "$s/demo.sh";exit;fi
export PYTHONDONTWRITEBYTECODE=1
sh "$s/build.sh" . "$o"
mv "$o/rebuild" "$o/trainer"
course=tests/experience43/course.txt
"$o/model" learn < "$course" > "$o/memory.txt"
cmp "$o/memory.txt" "$r/memory.txt"
expr=$(awk '$1=="gate" && $2==4 {print $3,$4}' "$o/memory.txt")
"$o/trainer" study $expr < "$course" > "$o/learned.txt"
cmp "$o/learned.txt" "$r/rebuild/learned.txt"
echo "Both offline learners match."
sh "$s/session.sh" . "$o" > "$o/sessions"
for mode in keep forget;do cmp "$o/$mode.txt" "$r/session/$mode.txt";done
echo "Both eight-round loops match."
compare() {
   dir=$1;shift
   for f in "$@";do cmp "$o/$dir/$f" "$r/$dir/$f";done
}
stage1() {
    dir=$1;shift
    python3 -B "$s/study.py" . "$o/model" "$o/$dir" "$o/memory.txt" "$@"
    compare "$dir" proofs.csv trials.csv summary.csv
}
stage2() {
    dir="rebuild/$1";shift
    python3 -B "$s/second.py" . "$o/model" "$o/trainer" "$o/memory.txt" "$o/learned.txt" "$o/$dir" "$@"
    compare "$dir" proofs.csv trials.csv summary.csv
}
stage1 primary held1 held2
stage1 further freshA freshB
stage2 final finalA finalB finalC
stage2 attacks g4 r3
compare rebuild/attacks g4.txt r3.txt
python3 -B "$s/session_eval.py" . "$o/model" "$o/trainer" "$o" "$o/session" replayA replayB
compare session pairs.csv answers.csv comparison.csv
python3 -B "$s/extended/check.py" . > "$o/extended"
cmp "$s/extended/check.txt" "$o/extended"
python3 -B "$s/confirm/check.py" . --save "$o/certs.json" > "$o/checks.csv"
python3 -B "$s/confirm/check.py" . --verify "$o/certs.json" > "$o/replay.csv"
for f in certs.json checks.csv replay.csv; do cmp "$o/$f" "$s/confirm/$f";done
python3 -B "$s/make_replay.py" . "$o" > "$o/page-check"
cmp "$o/replay.html" "$r/replay.html"
echo 'All non-timing measurements and supplementary proofs match.'
if [ "${1:-}" != --all ];then exit;fi
stage1 course course
stage1 development dev
python3 -B "$s/session_eval.py" . "$o/model" "$o/trainer" "$o" "$o/session" history
compare session envelope.csv
python3 -B "$s/test_proof.py"
python3 -B "$s/check.py" . tools/invariant43
python3 -B "$s/edge/billing.py" "$o/model"
python3 -B "$s/edge/check.py" "$o/model"
python3 -B "$s/confirm/small.py" > "$o/small"
cmp "$s/confirm/small.txt" "$o/small"
python3 -B "$s/truncate/check.py" . "$o/model" > "$o/course-check"
cmp "$o/course-check" "$s/truncate/course-check.txt"
python3 -B "$s/critique/review.py" . "$o/model" > "$o/review"
cmp "$o/review" "$s/critique/review.txt"
sh "$s/auditgate/run.sh" "$k" "$o/audit" "$o/model" > "$o/audit.log"
cmp "$o/audit.log" "$s/auditgate/report"
python3 -B "$s/debt/replay.py" . "$o/model" "$o/debt"
for f in records summary;do cmp "$o/debt/$f.csv" "$s/debt/out/$f.csv";done
python3 -B "$s/transfer/run.py" . "$o/model" "$o/transfer" > "$o/maps"
for f in "$s"/transfer/out/*.csv;do cmp "$f" "$o/transfer/${f##*/}";done
python3 -B "$s/wire/meter.py" build/goodboy tools/invariant43/edit.boy tools/experience43/questions/queue.boy "$course"
mkdir "$o/syntax"
python3 -B "$s/syntax/challenge.py" . "$o/syntax"
python3 -B "$s/syntax/crosscheck.py" . "$o/syntax"
for f in challenge.csv raw.log growth.csv;do cmp "$o/syntax/$f" "$s/syntax/results/$f";done
python3 -B "$s/initial/v1/evolution.py" . "$o/early" > "$o/start"
python3 -B "$s/initial/ablate.py" . "$o/early" >> "$o/start"
for f in changed.txt paired.csv discovery.csv counterfactual.csv isolate.csv learned;do cmp "$o/early/$f" "$s/initial/data/$f";done
sh "$s/implications/run.sh" . "$o/clauses"
for f in memory.txt proofs.tsv results.csv;do cmp "$o/clauses/$f" "$s/implications/records/$f";done
python3 -B "$s/forge/review.py" . > "$o/forge"
awk '{$NF="";print}' "$s/forge/review.txt" > "$o/desired"
awk '{$NF="";print}' "$o/forge" > "$o/current"
cmp "$o/desired" "$o/current"
sh tools/invariant43/lab.sh learn "$o/standalone" < "$course" > "$o/offline-stages"
for f in memory learned keep forget;do cmp "$o/standalone/$f.txt" "$o/$f.txt";done
sh tools/invariant43/lab.sh challenge "$o/standalone" first < "$course" > "$o/lab-attack"
cmp "$o/lab-attack" "$r/rebuild/attacks/g4.txt"
sh tools/invariant43/lab.sh solve "$o/standalone" second < "$s/finalC/pairs.txt" > "$o/answer"
awk '{print $2}' "$o/answer" | cmp - "$s/finalC/answers.txt"
echo 'Development controls, replay, and cost checks passed.'
