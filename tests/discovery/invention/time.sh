#!/bin/sh
# Pass the directory produced by replay.sh. Clock values are process CPU
# microseconds for eight full solves per case. Rotate the arm order.
set -eu
d=$1
shift
if [ "$#" = 0 ]; then set -- panels phase tags paging; fi
for family in "$@"; do cat "$d/$family.in"; done > "$d/fresh.in"
set -- 0 2 5 6 7 8 9 10
echo 'arm,solves,cpu_us,checksum' > "$d/cpu.csv"
for round in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16; do
    for arm in "$@"; do "$d/clock" "$arm" < "$d/fresh.in" >> "$d/cpu.csv"; done
    first=$1
    shift
    set -- "$@" "$first"
done
cat "$d/cpu.csv"
