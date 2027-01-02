#!/bin/sh
# Used only when the original offline lab is absent. The caller supplies
# an empty scratch directory, verifies the frozen inputs, then builds -j1.
set -eu
kit=${1:?expected a temporary kit directory}
echo 'No offline-lab archive. Building the current checkout compiler from source and checking it against the frozen experiments.' >&2
mkdir "$kit/tests" "$kit/tools" "$kit/evidence"
cp Makefile "$kit/"
cp tests/checked.mk "$kit/tests/"
cp -R compiler runtime stdlib "$kit/"
cp -R tests/experience43 "$kit/tests/"
cp -R tools/experience43 "$kit/tools/"
cp -R evidence/experience43 "$kit/evidence/"
