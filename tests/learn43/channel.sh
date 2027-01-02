#!/bin/sh
set -eu
T=$PWD/tests/learn43
E=$PWD/evidence/learn43
dest=$1
mkdir -p "$dest"
cp "$dest/../arena/core.h" "$dest/"
cp "$E/revised/f/policy.h" "$dest/strong.h"
cp "$dest/../revised-f/100.db" "$dest/start.db"
sed 's/prior+2\*support}/prior+2*support+signal_bias(e,i)}/' "$dest/strong.h" > "$dest/gated.h"
cc -std=c11 -O3 -I"$dest" "$T/signal.c" -o "$dest/rx"
(cd "$dest" && ./rx --choose < ../bank1.in > choices.txt)
test "$(wc -l < "$dest/choices.txt")" -eq 384
