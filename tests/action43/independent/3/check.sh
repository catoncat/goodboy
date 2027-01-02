#!/bin/sh
set -eu
exec python3 -B "$(dirname "$0")/judge.py" "${GOODBOY:-build/goodboy}"
