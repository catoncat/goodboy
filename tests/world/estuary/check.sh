#!/bin/sh
set -eu
d=tests/world/estuary
e=examples/estuary
for t in quotes instruments; do
    build/goodboy run "$e/notes.boy" "$d/$t.boy"
done
build/goodboy run "$e/town.boy" "$e/exchange.boy" "$e/notes.boy" "$d/memory.boy"
"${PYTHON:-python3}" -B "$d/replay.py" build/goodboy
