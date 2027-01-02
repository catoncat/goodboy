#!/bin/sh
set -eu
R=${1:?Use sh run.sh REPOSITORY OUTPUT [FROZEN_MODEL]}
D=${2:?choose a temporary directory}
mkdir -p "$D"
export TMPDIR="$D"
src="$R/tools/invariant43"
original="$R/tests/experience43/course.txt"
sed '/^            record_cost(g,i,slot,a,c,d);/i\
            print("trial "+show(i)+" "+show(slot)+" "+fmt(a)+" "+fmt(c)+" "+fmt(d)+" "+show(price(x,k))+" "+show(price(y,k))+" "+show(price(z,k)));
/^        compare_worlds(w,twin.world,renamed,b,s,g,size);/i\
        print("twin "+serialize(twin.world));print("rename "+serialize(renamed));
' "$src/learn.boy" > "$D/probe.boy"
"$R/build/goodboy" release "$D/probe" "$R/tools/experience43/questions/queue.boy" "$src/edit.boy" "$src/order.boy" "$src/wire.boy" "$src/gate.boy" "$D/probe.boy"
"$D/probe" learn < "$original" > "$D/raw"
grep -Ev '^(trial|twin|rename) ' "$D/raw" > "$D/instrumented"
if [ -n "${3:-}" ]; then
   "$3" learn < "$original" > "$D/frozen"
   diff -u "$D/frozen" "$D/instrumented"
fi
python3 -B "$(dirname "$0")/audit.py" "$original" "$D/raw" "${3:-$D/probe}"
