# Development and replay

1. `initial.py` combines random order with a minimum consistent projection. Among 88 devices in `baseline.txt`, nine incorrect acceptances gave −23 at probe 24. Constant hypotheses were excluded from acceptance because rare exceptions can hide.
2. `design.py` builds a greedy prefix. `v2.py` adds bitmaps, multiple partitions and algebraic completion. With seed 248 and 176 devices, 151 tables were exact after 96 queries. Rule overlays and joint flips still failed.
3. `v3.py` adds translation closure, monochrome region removal, exception probes and continued bisection. The same set reached 157 exact tables at 96. Near-affine and overlapping sparse regions reduced the stress score to −5 in `stress-v3.txt`.
4. `policy.py` tests priority reconstruction from bounding faces by color, circular offset constraints and single-point affine repair. Stricter early acceptance accompanied a stress score of 18 at 96. Negative cases remain recorded.
5. `passive.py` disables only adaptive sampling. On the same 88 devices at seed 248, switching to active sampling changed exact counts at 24, 48 and 96 from 44, 60, 64 to 49, 73, 79. Scores rose from 7, 47, 54 to 9, 58, 67.

Run in the output directory. The harness checks checkpoints. The use/bad columns give accepted and incorrectly accepted counts.

```sh
nice -n 12 python3 -B -S bench.py initial 248 4
nice -n 12 python3 -B -S bench.py v2 248 8
nice -n 12 python3 -B -S bench.py v3 248 8
nice -n 12 python3 -B -S bench.py passive 248 4
nice -n 12 python3 -B -S bench.py policy 248 4
nice -n 12 python3 -B -S stress.py policy 867391 10
nice -n 12 python3 -B -S check.py
shasum -a 256 -c freeze.sha256
```
