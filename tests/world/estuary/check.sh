#!/bin/sh
set -eu
d=tests/world/estuary
for t in quotes instruments; do
    build/goodboy run "$d/$t.boy"
done
build/goodboy run "$d/memory.boy"
"${PYTHON:-python3}" -B "$d/replay.py" build/goodboy
"${PYTHON:-python3}" -B tests/world/splice/trays.py build/goodboy
