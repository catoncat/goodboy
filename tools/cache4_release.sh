#!/bin/sh
# Optional, experimental Linux ARM64 release for workloads with mixed LRU hits
# and misses. Build in isolation and leave the installed kit unchanged.
set -eu
test "$#" -eq 1 || { echo "usage: $0 NEW_EXECUTABLE" >&2; exit 2; }
test ! -e "$1" && test ! -L "$1" || { echo 'choose a new output path' >&2; exit 2; }
root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
out=$(realpath -m -- "$1")
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
cd "$root"
cp -R compiler runtime stdlib "$work/"
python3 -B tools/cache4.py --export select > "$work/stdlib/objects.c"
(cd "$work" && GOODBOY_PACK=0 sh "$root/tools/kit-linux.sh" "$work/kit")
"$work/kit/goodboy" build "$work/dev" fighters/goodboy/jobs/*.boy
"$work/dev" --test fighters/goodboy/tests/*.boy
"$work/kit/goodboy" release "$work/app" fighters/goodboy/jobs/*.boy
"$work/app" --test fighters/goodboy/tests/*.boy
mkdir -p "$(dirname "$out")"
cp "$work/app" "$out"
sha256sum "$out"
