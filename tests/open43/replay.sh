#!/bin/sh
# Run in the research tree. Use a fresh output path, never the archived evidence.
set -eu
cd "$(dirname "$0")/../.."
test "$#" -eq 1 || { echo 'usage: sh tests/open43/replay.sh FRESH_DIRECTORY' >&2; exit 2; }
mkdir "$1"
for phase in first second final mend; do shasum -a 256 -c "evidence/open43/$phase.sha256"; done
for name in A B C D E F G H I J K L M; do (cd "evidence/open43/$name" && shasum -a 256 -c freeze.sha256); done
make -s -j1 open-study
python3 -B tests/open43/replay.py "$1"
