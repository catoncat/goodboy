#!/bin/sh
set -eu
src=tests/discovery/invention
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-extended.XXXXXXXX")
trap 'rm -r "$d"' EXIT
sh "$src/replay.sh" "$d"
sh "$src/sensor/check.sh" "$d"
sh "$src/boxes/check.sh"
sh "$src/direct/check.sh" "$d"
sh "$src/registers/check.sh"
sh "$src/holdout/check.sh" "$d"
