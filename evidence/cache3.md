# LRU read-or-fill ablation

On 2027-01-01, the single-threaded Apple M4 test used macOS ARM64 and Apple Clang 21. The [original job](https://github.com/CompilerBench/leaderboards/blob/main/fighters/python/jobs/lru.py) and [changed job](https://github.com/CompilerBench/leaderboards/blob/main/fighters/python/changes/lru.py) refresh recency on every read but expiration only on writes.

## Counterexamples

With uniformly random accesses across twice the capacity, about half hit. Both hits and full-cache misses detach and append one node. Only the node differs. `lru_read_or_fill(cache, key, value, tick, on_miss)` returns the existing value on a hit and installs and returns the supplied default on a miss or expiration. Separate read and write operations remain available.

[Round one](cache3-first.csv) rotated four implementations over 11 traces for 12 rounds. On uniform traffic, combining the API alone gave 1.040× and selecting the node only at capacity gave 0.995×. Generated code still branched between the current and oldest nodes. Modeling a non-full miss as detaching unused self-linked slot zero gave 1.669×, or 1.966× with TTL. Detaching zero leaves the list unchanged. A prior count increment offsets removal.

That design fell to 0.492× for one repeated key and 0.414× when switching every six accesses. The newest node needs only an expiry check and a write on expiration. [Round two](cache3-second.csv) retained standard detach and append operations with this shortcut. Uniform traffic gave 1.606×, TTL 1.763× and the two repeated-key cases 0.924× and 0.961×. Explicit tail prefetch reached only 1.419× on uniform input and was rejected. Large key spaces with frequent misses and concentrated hot keys still regressed to 0.803× and 0.899×.

## Held-out run

[Round three](cache3-blind.csv) compiled both .boy programs with Goodboy. Each request waited for its predecessor's reply. Measurements include parsing, generation, cache operations, clearing reused memory and process round trips. Ten alternating rounds across nine shapes per mode covered 1,220 new request pairs. Every answer agreed. Take the ratio of medians per shape and geometric mean across shapes.

| Mode | Nine-shape speedup | Capacity 1000, 100,000 steps, old | New | Wins |
|---|---:|---:|---:|---:|
| Standard | 1.359× | 743.81 µs | 510.23 µs | 10/10 |
| TTL | 1.504× | 873.99 µs | 476.44 µs | 10/10 |

Standard mode gave 0.990× at capacity 1 and 0.993× for 101 steps. Frequency was unlocked and scheduling affects short requests. Linux ARM64 needs separate measurement.

The [independent oracle](../tests/cache3.c) uses an ordered array to check explicit writes, repeated reads, expiry, wraparound, capacity above key-space size, zero values and invalid keys. Normal and ASan+UBSan builds passed 384 traces and 768,000 operations. Four regenerated files matched the experimental copies byte for byte.

## Reproduce

Run from the repository root with `build/goodboy` or override `GOODBOY`. Only `--save` overwrites archived CSV files.

```sh
python3 -B tools/cache3.py --study
python3 -B tools/cache3.py --sanitize
```

`--study` adds the first two ablations to normal verification and held-out testing. `--export DIR` writes the two .boy sources and complete objects.c and objects.h candidates with an alt- prefix to an existing temporary directory.
