# TAS 6.114.514 single round and offline projection

On 2027-01-01 the [PR #44](https://github.com/CompilerBench/leaderboards/pull/44) [official job](https://github.com/CompilerBench/leaderboards/actions/runs/53098878917/job/164427062807) ran one round on four Neoverse-N2 cores, passing 480 answers. The [numbers-tas tas.json](https://github.com/CompilerBench/leaderboards/actions/runs/53098878917/artifacts/18384798725) provides measurements. See the [summary](tas6-summary.json) for SHA-256, source and score components. Groups are numerical, data, objects, text tools and libraries. Rule digests and reference answers matched the earlier local run.

| Metric | [TAS v5 snapshot](field.json), 15 rounds | TAS v6 PR, 1 round |
|---|---:|---:|
| Source tokens / gzip ratio / change tokens | 11,550 / 3.682 / 594 | 10,131 / 3.491 / 486 |
| Development cycle | 845.922 ms | 840.923 ms |
| Startup / resident memory | 0.345 ms / 0.5 MiB | 0.310 ms / 0.5 MiB |
| Geometric mean Peak | 1.7400 ms | 1.5596 ms |
| Geometric mean additional memory | 1.025 MiB | 1.028 MiB |
| Deployment / development disk | 0.665 / 1.511 MiB | 0.658 / 1.547 MiB |

## Projection

Keep [Racce's three-round measurements](optimized.json) and [disk differences](disk-optimized.txt) calibrated against the actual TAS v5 opponent. Hold that estimate fixed, replace TAS in the 33-language snapshot with the single v6 round, insert the candidate and recompute all weights. **These projections use no measured Goodboy PR results.**

| Opponent | Candidate score | TAS score | Margin | Candidate head-to-head score |
|---|---:|---:|---:|---:|
| TAS v5 | 82.143 | 79.934 | +2.209 | 53.567 |
| TAS v6 | 82.108 | 80.777 | +1.332 | 52.418 |

The margin narrowed by about 0.88 points. Timing sessions, machines and sample counts differ. One round cannot establish a stable winner. The script first reproduces 33 ranks and scores rounded to one decimal place. Supplying only raw Goodboy PR JSON uses its six metrics directly, bypassing the estimate. The two PRs did not run as paired entries even on the same CPU model.

## Reproduction

Run the first command from repository root to reproduce the table offline. The others accept JSON extracted from official timing artifacts. Either input can be `-` for standard input. The original artifacts may expire.

```sh
python3 -B tools/next_tas.py
python3 -B tools/next_tas.py --tas /path/to/tas.json
python3 -B tools/next_tas.py --goodboy /path/to/goodboy.json
python3 -B tools/next_tas.py --tas /path/to/tas.json --goodboy /path/to/goodboy.json
```
