# Collections and objects in Goodboy 0.4

Five programs and three variants use checked Goodboy. Route constructs the graph and runs Dijkstra with a monotone window queue because each relaxation adds at most 256. Words counts via a hash table. Its variant orders indices lexicographically by byte, then stably by descending frequency. Cache expiry follows writes and hits change recency alone. Shapes retains 1024 stateful objects and calls a common method that chooses the state update and return value by kind.

The [standard library](../../compiler/bind_data.h) supplies a short-key counter, window queue and LRU cache. Entry code generates inputs, edges, relaxation loops, object behavior, tree insertion, historical lookup and reduction.

## Deriving versions from tree updates

The [persistent tree](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/snapshots.boy) only inserts keys. Each child changes from absent to present once. Number nodes in creation order and save the highest number per version. A higher child number means that link was absent in the queried version. Duplicate keys retain the previous bound. Deletion or rotation would require link history.

The 0.3 path-copying implementation reserved `20n+1` nodes of 12 bytes and n root indices of 4 bytes, growing as needed. The new one reserves `n+1` nodes, n version numbers and 12 query slots. For n = 10,000 initial payload fell 93.4%, from 2,440,012 to 160,060 bytes. This excludes allocator, alignment and other overhead. Measure process RSS separately.

## Small ablation

Six rounds rotated release builds on a busy M4. Each used 24 known inputs and `engine/clock.c` with a 55 ms target. Values are median times and median paired ratios of 0.3 to candidate. Prototype builds included different numbers of tasks. Variability prevents official score projections.

| Task | Implementation | μs/request | Paired speedup |
|---|---|---:|---:|
| snapshots 10000 | 0.3 path copying | 6491 | 1.00× |
| | Upper bound, serial queries | 5191 | 1.37× |
| | Upper bound, merged left/right insertion | 5009 | 1.29× |
| | Merged, 4 interleaved paths | 3893 | 1.71× |
| | Merged, 8 interleaved paths | 4138 | 1.57× |
| words 50000 | 0.3 short strings on stack | 4807 | 1.00× |
| | Shared append buffer | 8258 | 0.52× |
| | 8-byte array keys | 4286 | 0.82× |
| | 64-bit keys | 4055 | 1.04× |

Four interleaved paths fold only valid tail results in order. Short keys hold up to seven nonzero bytes in a 64-bit value with used bit count in the high eight bits. Direct byte appends avoid large buffers and slices. Shared functions compute word lengths and letters. The word-count difference from 0.3 is too small to establish a gain.

Initial paired speedups against 0.3 for route, shapes and lru were 0.85×, 0.98× and 1.13×. Route needs another test under stable load.

## Verification

```sh
python3 -B tests/v4_data.py build/goodboy --arena build/repos/leaderboards
```

The [test script](../../tests/v4_data.py) passed 237 ordinary and 51 variant answers per build mode. Ordinary cases comprised 120 archived full-size answers, 5 examples, 44 independent path-copying controls and 68 upstream answers. Variants included 9 existing and 42 additional answers. A separate client checked table growth and slicing, empty and non-ASCII keys, circular queues, eviction and expiry. Both modes detected 13 runtime errors. The frontend rejected 4 type errors in dead branches. Use `--api-only` for the library alone.
