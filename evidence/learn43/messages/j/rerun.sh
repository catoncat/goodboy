#!/bin/sh
set -eu
mkdir -p work
nice -n 15 python3 -B make.py
nice -n 15 cc -std=c11 -O3 -DSTRATEGY='"strong.h"' driver.c -lm -o strong
nice -n 15 cc -std=c11 -O3 receive.c -lm -o rx
nice -n 15 python3 -B bench.py work/final- bytes empty random shuffle strong > work/final.log
cat work/final.log
sed -n '6273,6284p' dev.txt > work/replay.in
nice -n 15 ./rx bytes.bin < work/replay.in > work/replay.out 2>work/replay.trace
cat work/replay.out
tail -n 3 work/replay.trace
