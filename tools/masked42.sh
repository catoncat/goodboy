#!/bin/sh
# Only the portable development kit is used. Do not replace the project's frontend.
set -eu
root=$(pwd)
make -s -j1 kit
trial=$(mktemp -d "${TMPDIR:-/tmp}/goodboy-masked.XXXXXXXX")
trap 'rm -r "$trial"' EXIT
cp -R compiler "$trial/"
(cd "$trial" && patch -s -p1 <"$root/evidence/v42/masked-rank.patch")
cp compiler/goodboy "$trial/goodboy"
chmod +x "$trial/goodboy"
ln -s "$root/build/lib" "$trial/lib"
ln -s "$root/build/include" "$trial/include"
"${CC:-cc}" -std=c11 -O3 -Wall -Wextra -Werror "$trial/compiler/frontend.c" -o "$trial/goodboy-cc"
if [ "${1:-}" = --parts ]; then
    python3 -B tools/dispatch_parts42.py build/goodboy "$trial/goodboy"
    exit
fi
python3 -B tools/dispatch42.py build/goodboy --candidate "$trial/goodboy" "$@"
python3 -B tests/typed_rank.py "$trial/goodboy"
python3 -B tests/recurrences.py "$trial/goodboy"
