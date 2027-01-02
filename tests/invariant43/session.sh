#!/bin/sh
set -eu
root=$(cd "$1" && pwd)
out=$(cd "$2" && pwd)
src=$root/tools/invariant43
cc=$root/build/goodboy
# Reuse the frozen compiler and only strip its executable entry point.
"$cc" release "$out/circle" "$root/tools/experience43/questions/queue.boy" "$src/edit.boy" "$src/order.boy" "$src/gate.boy" "$src/wire.boy" "$out/shared.boy" "$src/rebuild/forge.boy" "$src/session/circle.boy"
# Give both conditions exactly the same operations discovered earlier.
anchor=$(awk '$1=="baseline"{print $2}' "$out/learned.txt")
arms=$(awk '$1=="choose"{for(i=2;i<=5;i++) print $i} $1=="gate" || $1=="policy"{print $5;print $6}' "$out/memory.txt" "$out/learned.txt" | sort -nu | grep -vx "$anchor")
for mode in keep forget;do
  "$out/circle" "$mode" 8 "$anchor" $arms < "$root/tests/experience43/course.txt" > "$out/$mode.txt"
  cat "$out/$mode.txt"
done
