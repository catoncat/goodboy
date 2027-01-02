#!/bin/sh
# Run from the research repository. Reuses no prior solver processes.
set -eu
umask 077
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then echo "usage: $0 EMPTY_DIR [full]" >&2; exit 2; fi
mkdir -p "$1"
d=$(cd "$1" && pwd -P)
test -z "$(ls -A "$d")" || { echo "expected empty destination" >&2; exit 2; }
e=$PWD/evidence/learn43
t=$PWD/tests/learn43
for a in plan choice reserve decision dream-plan signal/lock signal/sealed messages/lock shrink independent; do
    shasum -a 256 -c "$e/$a.sha256" >/dev/null
done
for a in "$e"/field/* "$e"/revised/* "$e"/authors/* "$e"/messages/j "$e"/messages/k; do
    (cd "$a" && shasum -a 256 -c freeze.sha256 >/dev/null)
done
make -s -j1 cards
python3 -B "$t/prepare.py" "$d/arena"
(cd "$d/arena" && shasum -a 256 -c "$e/lab.sha256")
cmp "$d/arena/core.h" "$e/engine/core.h"
for i in 1 2; do python3 -B "$t/banks.py" "$d" "$i"; done
for i in 3 4; do python3 -B "$t/reserve.py" "$d" "$i"; done
(cd "$d" && for i in banks third fourth; do shasum -a 256 -c "$e/$i.sha256"; done)
run() { python3 -B "$t/measure.py" "$d" "$@" --check; }
run 1 revised-f "$e/revised/f/policy.h"
run 2 blind-f "$e/revised/f/policy.h"
mkdir "$d/native"
python3 -B "$t/native.py" "$d" native 1 2 3 4
python3 -B "$t/audit.py" "$d"
mkdir -p "$d/packed"
cp "$e"/signal/direct.txt "$e"/signal/language.txt "$d/packed/"
python3 -B "$t/pack.py" "$d/packed"
for item in "$d"/packed/*.bin; do cmp "$item" "$e/signal/$(basename "$item")"; done
for channel in j k; do
    at="$d/message-$channel"
    mkdir "$at"
    cp -R "$e/messages/$channel/." "$at/"
    cp "$d"/arena/core.h "$d"/arena/driver.c "$d"/arena/course.txt "$d"/arena/dev.txt "$e"/messages/new.txt "$at/"
    cp "$e/revised/f/policy.h" "$at/strong.h"
    cp "$d/revised-f/100.db" "$at/start.db"
    (cd "$at" && python3 -B make.py && shasum -a 256 -c freeze.sha256)
done
python3 -B "$t/channel_eval.py" "$d"
python3 -B "$t/shrink.py" "$d"
python3 -B "$t/followup.py" "$d"
python3 -B "$t/replicate.py" "$d"
sh "$t/integration.sh" "$d/integration"
if [ "${2:-}" = full ]; then
    run 1 cold "$t/empty.h" --ends
    run 2 blind-empty "$t/empty.h" --ends
    for kind in WHOLE GROW CACHE; do
        run 1 "$kind" "$t/legacy.h" --define "LEGACY=K_$kind"
        run 2 "blind-$kind" "$t/legacy.h" --define "LEGACY=K_$kind"
    done
    for v in pool edges socket lateral alias together; do run 1 "$v" "$e/development/$v.h"; done
    for k in a b c d e f; do
        run 1 "field-$k" "$e/field/$k/policy.h"
        if [ "$k" != f ]; then
            run 1 "revised-$k" "$e/revised/$k/policy.h"
            run 2 "blind-$k" "$e/revised/$k/policy.h"
        fi
    done
    for x in 387 1183 7879; do run 2 "order-$x" "$e/revised/f/policy.h" --order "$x" --ends; done
    for x in 33737 80257; do run 2 "sample-$x" "$e/revised/f/policy.h" --offset "$x" --ends; done
    python3 -B "$t/verify_products.py" "$d"
fi
python3 -B "$t/check.py" "$d"
