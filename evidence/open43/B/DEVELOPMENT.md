# Development comparisons

Exact counts are for 24, 48 and 96 probes. Compare only matched task samples.

| Experiment | Seed | Devices | Exact | Observation |
|---|---:|---:|---|---|
| `initial.py`, minimum projection |7|60|11 / 17 / 37|Early scores −29 and −19. A complete small table can still be wrong.|
| Multiple representations |7|40|10 / 23 / 29|Using the smallest numerical mask rather than the fewest set bits lost even three-switch cases.|
| Bit count fix and interval bisection |7|60|23 / 42 / 51|Single-point flips and rare exceptions exposed full-table risks.|
| Subtract affine background, probe exception neighbors, cache compatible count partitions |7|60|26 / 46 / 52|At 48 probes the rare group rose from 0/3 to 3/3. Mean CPU fell from 15.5 to 6.7 ms.|
| Conditional branching |7|60|27 / 46 / 53|All tree cases exact at the end. A new seed exposed threshold mistakes.|
| Conditional, new seed |988|100|47 / 74 / 87|Two false acceptances on weighted cases at 48.|
| Monotone closures and boundary probes |988|100|47 / 74 / 86|Uncertain direction reduced exactness. This option was dropped.|
| Check omitted variables and tighten acceptance |988|100|47 / 74 / 88|At 48 the score rose from 60 to 66. One false acceptance remained at 96.|
| Final retest |7|60|28 / 46 / 52|One fewer final table than branching. Scores were 14, 44 and 49.|

Combined changes permit only joint attribution. See REPORT.md for a fresh 200-device test. Each text row records category, count and then exact tables, unseen accuracy percentage, correct accepted / accepted and net score per checkpoint. Seeds and functions in `experiment.py` regenerate parameters and truth. The initial method is a historical baseline.

Run one command at a time from the parent of the original outputs directory.

```sh
nice python3 -B outputs/experiment.py initial 7 3
nice python3 -B outputs/experiment.py policy 7 3
nice python3 -B outputs/experiment.py policy 988 5
nice python3 -B outputs/experiment.py policy 49031 10
nice python3 -B outputs/stress.py
```

Add `--detail` to the experiment commands for unseen errors, acceptance and changes of hypothesis per device.
