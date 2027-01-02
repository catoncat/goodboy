#!/bin/sh
# Build both research teachers and the runner outside the source tree.
set -eu
root=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
src=$root/tools/invariant43
q=$root/tools/experience43/questions/queue.boy
cc=$root/build/goodboy
sed '/^fn main()/,$d' "$src/learn.boy" > "$out/shared.boy"
"$cc" release "$out/model" "$q" "$src/edit.boy" "$src/order.boy" "$src/gate.boy" "$src/wire.boy" "$src/learn.boy"
"$cc" release "$out/rebuild" "$q" "$src/edit.boy" "$src/order.boy" "$src/gate.boy" "$src/wire.boy" "$out/shared.boy" "$src/rebuild/profit.boy" "$src/rebuild/forge.boy"
