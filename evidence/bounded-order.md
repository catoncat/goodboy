# Counting keys during generation

On 2027-01-01, compare three end-to-end paths from key production through consumption on Apple M4, Apple Clang 21, `-O3`, one process and one thread. Each produces all keys and sorted indices in ascending key order with forward and reverse ties. The baseline calls `rc_order(..., RC_ORDER_AUTO)`. The checked path validates keys while building counts after generation. The fused path validates and counts during generation. Both scatter by prefix sums only after validation and use the original sort for every key on a range failure. Check every index, final value and baseline permutation.

For dense, nonmonotone data, fusion gave the larger gain. Using width alone lost on sorted and sparse inputs. A conservative candidate requires no more buckets than records and a source unlikely to be monotone. Otherwise retain the baseline or test a prefix for both rises and falls before enabling fusion.

| Dataset | Cases per round | Check while counting | Count during generation |
|---|---:|---:|---:|
| Development, uniform, buckets ≤ n | 162 | 1.036× | 1.145× |
| Development, about 7/8 identical, buckets ≤ n | 162 | 1.016× | 1.360× |
| Held out, buckets ≤ n | 216 | 1.034× | 1.141× |
| Held out, all | 324 | 0.943× | 1.035× |
| Equal, ascending or descending | 54 | 0.504× | 0.662× |
| Last key out of bounds | 18 | 0.969× | 0.994× |
| Public size, 100,000 keys and 4,096 buckets | 24 | 1.035× | 1.156× |
| Same, descending index for ties | 24 | 1.039× | 1.147× |

Rotate which strategy starts each ABC-CBA trial and average paired measurements. Batch short cases. Report the median across three independent processes of each group's geometric mean baseline/candidate time. Timing includes temporary count-table allocation and release, excluding preallocated keys and outputs, communication, parsing and external scheduling. Cores and frequency were unconstrained. [First-run details](bounded-m4.csv) and [three-run summary](bounded-repeat.csv) retain regressions. At n=512 with 65,536 uniform buckets the first run gave only 0.092×, nearly an elevenfold slowdown.

Development used lengths 512, 8192 and 65536 with 4-, 8-, 12- and 16-bit keys. Held-out lengths 1579, 21113 and 92009 used 5-, 11- and 15-bit keys and an extra position-dependent nonuniform generator. Noncompetition cases used an independent position-sensitive polynomial fold. The final public-size run used 24 seeds. First-run forward medians were 249.75, 241.00 and 220.25 µs. Three native runs and one ASan+UBSan run passed 876 cases each. All 24 forward results matched the [published data](https://compilerbench.github.io/leaderboards/data/numbers.json). Reverse ties used general sorting and ordering assertions.

## Score sensitivity

Start with the [six-axis estimate](model.txt). Assume full transfer of forward speedup to this job and keep 19 other jobs and five axes fixed. Multiply Peak cost by `speedup ** (-1/20)`. Rescore the [33-language field](field.json) with `tools.project.project`. Checked counting cuts estimated aggregate Peak time by 0.17%, moving the score from 82.143 to 82.147 and head-to-head from 53.567 to 53.573. Fusion cuts 0.72%, moving scores to 82.160 and 53.595. This static projection excludes changes to source metrics, build and disk. The target compiler and hardware still require measurement.

## Reproduce

From the repository root link only the existing sorting runtime. Standard output contains one CSV run.

```sh
d=$(mktemp -d)
cc -std=c11 -O3 -Wall -Wextra -Werror tools/bounded_probe.c runtime/order.c -o "$d/probe"
"$d/probe"
rm "$d/probe"
rmdir "$d"
```
