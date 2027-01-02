# Goodboy 0.1 performance and verification

Historical measurements from 2027-01-01. [Compiler revision b534068](https://github.com/catoncat/goodboy/tree/b534068e1083b3119bee12e0c837695cb7acd0cd) · [Entry PR #47](https://github.com/CompilerBench/leaderboards/pull/47) · [Entry revision 56ff9a8](https://github.com/catoncat/leaderboards/tree/56ff9a881717d3b121199413c43836794be7d7af/fighters/goodboy)

## Paired local timings

| Opponent | Goodboy | TAS | Lower Goodboy time | TAS / Goodboy | Excluding life |
|---|---:|---:|---:|---:|---:|
| TAS 5.114.514 | 0.6427 ms | 1.2419 ms | 19/20 | 1.93× | 1.69× |
| TAS 6.114.514 | 0.6348 ms | 1.1085 ms | 16/20 | 1.75× | 1.52× |

Each row is a separate single-round comparison in a two-core Debian 13 ARM64 VM with 1 GiB on an Apple M4. Execution order alternated by job. The upstream [clock.c](https://github.com/CompilerBench/leaderboards/blob/af68be65dc8c6c26fb24a72fa58728bf2f89d241/engine/clock.c) ran each job for at least a second and five answers. Check every answer, take the second-half median and report the geometric mean over 20 jobs. Removing life tests sensitivity to one job.

The [v5 entry](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241/fighters/tas) and [v6 PR #44 entry](https://github.com/CompilerBench/leaderboards/tree/c8e8361034731947fb0a5baf09113ff34cd522e0/fighters/tas) used verified archives and their own build manifests. In the [comparison harness](../tools/duel.py) records, `app` represents Goodboy. Historical submission logs and paired JSON are outside this checkout.

Goodboy took longer against v6 on squeeze (+9.1%), nbody (+4.4%), shapes (+2.9%) and mix (+0.9%). A single round cannot establish the stability of small differences.

## Score sensitivity

The model reproduced all 33 ranks and one-decimal scores in the [field snapshot](field.json). It estimated five axes from [three prior rounds](optimized.json) against v5 and [local file differences](disk-optimized.txt). For Peak, scale official group times by measured job ratios. The v5 baseline used 15 rounds and v6 used [one PR round](tas6-estimate.md). Replace TAS, add Goodboy and recompute the field weights. Only Peak changes across timing scenarios.

| Scenario | Goodboy | TAS | Difference | Projected rank |
|---|---:|---:|---:|---:|
| v5 measured ratio | 82.18 | 79.93 | +2.25 | 1 |
| v6 measured ratio | 82.16 | 80.77 | +1.39 | 1 |
| v6 tied on life only | 81.78 | 80.79 | +0.98 | 1 |
| v6 tied on all timed jobs | 80.67 | 80.84 | −0.17 | 2 |

These are historical estimates. Machine differences, startup noise and Docker disk accounting can change the margin. The [development toolchain](goodboy-disk.txt) occupied about 20.0 MB versus 0.98 MB for v5. Static programs measured 108,304 and 93,185 bytes. See the [startup study](startup-probe.md) and [joint memory and build stress test](stress-model.txt).

Earlier records use the Racce name and .ra extension. The three-round development times were 149.82 versus 805.81 ms and Peak times 0.6741 versus 1.2829 ms. See the [comparison table](comparison.txt). A separate local run of the official script after renaming yielded 137.43 ms and 0.6655 ms without Docker disk data.

## Verification scope

The entry contained `fighters/goodboy/`, the generated workflow and a .boy registration in `engine/filetypes.py`. The pinned source archive rebuilt to files matching the local installation. Historical checks included the [24 small jobs](goodboy-tiny.log), 72 expectations, eight changes, type and bounds failures, and 480 correct fight answers. Nine of 69 upstream tests skipped missing site or leaderboard data.

Independent checks used 402 main and 131 changed cases from the Python reference, repeated under ASan and UBSan, plus 2,048 ordering and 2,184 grid tests. The old implementation checked direct vector indices. Native C pointers, aliases and ordinary arrays required separate care. The local Debian ARM64 environment used Apple container. See the [upstream check](https://github.com/CompilerBench/leaderboards/actions/runs/53110312715) and historical [submission process](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#9-open-the-pull-request) and [retesting procedure](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#numbers).

## Optimization evidence

- [Stable sorting](order-learning.md) beat the best training-set fixed policy by 1.342× on 320 held-out samples. Both selectors chose counting sort for all 24 public inputs.
- [Equal key multisets](locality-order.md) of size 49,152 reversed the preferred algorithm after reordering. A page-count signal replaced adjacent descents but misclassified repeated sparse keys. Adding a repetition guard gave a [1.123× geometric mean](locality-final.md) over 84 held-out samples with a neutral median. The candidate remained experimental.
- [Matrix multiplication](mm-search.md) replaced explicit unrolling with a short paired-load loop. Training excluded the target shape. The adopted implementation delivered 1.656× on nine unseen shapes. [Method synthesis](shape-search.md) found seven control bytes with limited whole-program Linux benefit.

### Counting during key generation

The [three-way comparison](bounded-order.md) found a larger benefit from counting while generating keys than skipping a scan alone. Unconditional fusion hurt sorted and sparse inputs. The experimental `rank` frontend used unsigned shifts or masks to hint at bounds and sampled 32 initial items. Wide ranges, short inputs, monotone prefixes, incorrect hints and allocation failure selected general stable sorting. Both paths kept all keys, all indices and both tie directions. This version required `GOODBOY_EXPERIMENTAL_RANK`.

[Nine alternating rounds](rank-arm.json) used 24 seeds and 0.125 seconds per version per round. Forward medians fell from 319.73 to 277.88 µs. The paired geometric mean was 1.087× including one 504.48 µs outlier. Reverse ties gave 1.156×. Treating regular sorting as one of 20 jobs implies approximately 0.42% higher Peak speed before other axes. Of 590 checks, 198 fused and 392 fell back. Three standalone callers added 132 inputs. See the [whole-program comparison](../tools/rank_ablation.py).

## Reproduce

Run from the project root. The first command replays the historical projection. The second requires local `evidence/submission/goodboy-pair.json` and `goodboy-tas6-pair.json`. The third checks the experimental code. The final command accepts measured official data directly.

```sh
python3 -B tools/next_tas.py
python3 -B tools/paired_report.py
make -j2 rank-study
python3 -B tools/next_tas.py --goodboy /path/to/goodboy.json
```
