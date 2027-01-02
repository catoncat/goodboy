#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
make -s -j1 kit
exec "${PYTHON:-python3}" -B tests/find43/replay.py
