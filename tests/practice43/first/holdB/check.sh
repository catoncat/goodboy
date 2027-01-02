#!/bin/sh
set -eu
here=$(CDPATH= cd "$(dirname "$0")" && pwd)
export TMPDIR="$here"
exec python3 -IB "$here/judge.py" "${GOODBOY:-build/goodboy}" "$@"
