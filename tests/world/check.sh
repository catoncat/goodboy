#!/bin/sh
set -eu
unset PYTHONOPTIMIZE
tmp=$(mktemp -d "${TMPDIR:-/tmp}/gb-town.XXXXXXXX")
trap 'rm -r "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
g=build/goodboy
d=tests/world
py=${PYTHON:-python3}
sh "$d/native.sh"
"$g" run "$d/rotation.boy"
"$g" run "$d/notes/dispatch.boy"
sh "$d/consent/check.sh"
"$py" -B "$d/dialogue/check.py" "$g"
sh "$d/estuary/check.sh"
sh "$d/promise/check.sh"
"$py" -B "$d/notes/check.py"
"$py" -B "$d/consent/matrix.py"
"$g" release "$tmp/night" "$d/night_shift.boy"
"$tmp/night" > "$tmp/night.trace"
"$py" -B "$d/night_shift.py" < "$tmp/night.trace"
"$g" release "$tmp/radio" "$d/interferometry.boy"
"$py" -B "$d/interferometry.py" "$tmp/radio"
"$g" release "$tmp/kilns" examples/kilns.boy
"$tmp/kilns" trace > "$tmp/chart"
"$g" run examples/kilns.boy -- trace > "$tmp/other"
cmp "$tmp/chart" "$tmp/other"
"$py" -B "$d/kilns.py" < "$tmp/chart"
(cd "$d" && "$py" -B endurance.py ../../build/goodboy)
"$py" -B "$d/notation/check.py" "$g"
"$py" -B "$d/radio/check.py"
"$py" -B "$d/seek/oracle.py" "$g" "$tmp"
"$py" -B "$d/delta.py" "$g"
"$py" -B "$d/market/layout_check.py"
"$py" -B "$d/market/study.py" "$g" --smoke --sections dev new
"$g" run "$d/barriers/closed.boy"
"$py" -B "$d/barriers/foreign/oracle.py" "$g"
"$g" run "$d/barriers/pool.boy"
"$py" -B "$d/barriers/foreign/oracle.py" "$g" --single
"$g" check "$d/barriers/names.boy"
"$py" -B "$d/barriers/challenge/oracle.py" "$g"
"$g" run "$d/barriers/units.boy"
"$g" run "$d/barriers/era.boy"
sh "$d/eras/check.sh"
"$py" -B "$d/barriers/scale/check.py" "$g"
sh "$d/group/check.sh" "$g"
"$py" -B "$d/group/pulses.py" "$g"
"$py" -B "$d/barriers/transfer/check.py" "$g"
"$py" -B "$d/barriers/transfer/witness.py" "$g" > "$tmp/witness"
"$py" -B "$d/barriers/refine/check.py" "$g"
"$py" -B "$d/barriers/challenge/oracle.py" "$g" --refine
for probe in ceiling filters ambiguity channels; do
    "$py" -B "$d/group/$probe.py" "$g"
done
"$py" -B "$d/barriers/pigments/check.py" "$g"
"$py" -B "$d/barriers/pigments/scope.py" "$g"
"$py" -B "$d/group/delivery_witness.py" "$g"
"$py" -B "$d/group/delivery_questions.py" "$g"
