#!/bin/sh
# Print a day from the native program. No advisor or Python required.
set -eu
cd "$(dirname "$0")/../.."
if [ ! -x build/goodboy ]; then make -s -j1 kit; fi
d=$(mktemp -d "${TMPDIR:-/tmp}/gb-pier.XXXXXXXX")
trap 'rm -r "$d"' EXIT
trap 'exit 1' HUP INT TERM
build/goodboy release "$d/quay" examples/counter.boy examples/route.boy examples/quay.boy
{
    echo 24
    cat tests/quay43/course.tsv
    echo "41 local 1 1 1 1 2 1 - 0 *"
} | "$d/quay"
