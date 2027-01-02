#!/bin/sh
# Install only in a caller-owned, empty work directory on Apple Silicon.
set -eu
umask 077
export LC_ALL=C
if [ "$#" -ne 1 ]; then echo "usage: $0 NEW_OR_EMPTY_DIRECTORY" >&2; exit 2; fi
if [ "$(uname -s)-$(uname -m)" != Darwin-arm64 ]; then
    echo "These PyTorch wheels and the disk budget are for macOS arm64." >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd -P)
if [ ! -d "$1" ]; then mkdir "$1"; fi
d=$(cd "$1" && pwd -P)
if [ -n "$(ls -A "$d")" ]; then echo "$d is not empty" >&2; exit 2; fi
mkdir "$d/ec" "$d/tmp"
export TMPDIR="$d/tmp" UV_NO_CACHE=1 UV_CONCURRENT_DOWNLOADS=1
export UV_CONCURRENT_INSTALLS=1 UV_CONCURRENT_BUILDS=1 RAYON_NUM_THREADS=1
rev=cb0e63f5c33cd2de360b791038b0f5272750270e
cd "$d/ec"
# Only the recognition import closure. Python loads this as a namespace
# package without the upstream __init__ links for historical pickles.
while read -r _ path; do
    mkdir -p "${path%/*}"
    curl -fsSL --proto '=https' --max-time 45 --retry 2 \
        "https://raw.githubusercontent.com/ellisk42/ec/$rev/$path" -o "$path"
done <"$here/upstream.sha256"
shasum -a 256 -c "$here/upstream.sha256"
cd "$d"
uv venv --no-project --no-python-downloads --no-cache --python 3.11.14 venv
uv pip install --no-cache --python venv/bin/python --only-binary ':all:' \
    -r "$here/requirements.txt"
echo "Reference Python: $d/venv/bin/python"
