#!/bin/sh
set -eu
root=$(cd "$1" && pwd)
out=$(mkdir -p "$2" && cd "$2" && pwd)
cd "$(dirname "$0")"
t=$(mktemp -d "$out/gb-proof.XXXXXXXX")
trap 'rm -r "$t"' EXIT
export TMPDIR=$t
orig="$root/tools/experience43/questions"
sed '/^fn main()/,$d' "$orig/ask.boy" > "$t/scorer.boy"
"$root/build/goodboy" release "$t/derive" "$orig/queue.boy" "$t/scorer.boy" discover.boy
"$root/build/goodboy" release "$t/ask" "$orig/queue.boy" "$orig/ask.boy"
"$t/derive" train < "$root/tests/experience43/course.txt" > "$out/memory.txt"
cat "$out/memory.txt"
python3 -B verify.py "$root" "$out" "$t"
