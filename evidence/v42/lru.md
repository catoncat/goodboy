# Two access paths through LRU

With a full cache, 0.4.1 chose a node before reading its neighbors. The next read depended on whether the key existed. [read_or_fill](../../stdlib/objects.c) loads the requested and least recently used candidates concurrently. If capacity exceeds one and the request differs from the tail, the old tail survives and can receive the new access directly.

## Changing the last write

[fast3](lru-fast3.patch) reads both candidates, picks a new head on hit or miss and sets its predecessor to the sentinel. In fast4, unlinking a present key already connects its neighbors, even when it was the head. Only an absent key requires linking the old head's successor to the sentinel. Redirecting redundant writes to a dummy slot removes the dependency on new head selection. Hardware counters would be needed to confirm the mechanism.

[First Linux ARM64 GCC 14 results](lru1.json) used 24 inputs of capacity 1,000 and length 100,000 in 12 alternating rounds with every answer checked. Ratios are median paired control/fast4 times. The upstream timer used at least 35 ms per window. These are screening results.

| Control | Median μs | Paired fast4 speedup | fast4 wins |
|---|---:|---:|---:|
| fail, original cache object | 1842.44 | 1.611× | 12/12 |
| tas7 | 1802.92 | 1.666× | 12/12 |
| cold, old cache with nonreturning bounds failure | 1664.04 | 1.439× | 12/12 |
| fast3, dependent write to selected head | 1752.31 | 1.501× | 12/12 |
| fast4, repair old head's successor only on miss | 1150.04 | 1.000× | — |

Only recompiled candidates saw the global `_Noreturn` declaration. Comparing fast3 against fast4 better isolates the write policy.

## Correctness

An expired `get` removal or `put` eviction clears both links. Unlinking an absent key then writes only to the dummy slot. Restore its two zero links afterward. Expired but present keys still move and refresh value and write time without evicting another key. Tail hits check expiry without moving. Capacity one and partially filled caches use ordinary unlink and append.

[Differential checks](../../tests/lru42.c) against an age-ordered array compared every return, size, live ordering, value, write time, absent links, dummy and sentinel. The 1,517 traces covered 846,795 operations, capacities one and two, fewer keys than capacity, repeats, mixed APIs, expiry boundaries and 32-bit clock wrap. [Original tests](../../tests/cache3.c) added 768,000 operations. Both [passed](lru-tests.log) optimized and ASan/UBSan builds. Deliberate bounds errors exit 2.

## Input changes

On [the original stream](lru-oldstream.json) versus 0.4.1, ordinary and TTL modes each won five of six groups at geometric mean speedups 1.270× and 1.311×. Capacity 2 and length 1,687 regressed to 0.872× and 0.891×. Reference validation had inadvertently overwritten the original seed. The default now records the actual 4294967295. Pass an explicit seed for independent requests.

An [independent stream](lru-retest.json) used seed 810294756, six capacity/length groups per task, five requests per group and six rotating runs of at least 70 ms each. Ordinary and TTL won five groups each at 1.243× and 1.301×. Both short capacity-2 groups regressed, to 0.946× and 0.832×. Ordinary also beat TAS in all six groups at 1.322× geometrically. TTL compared only Goodboy builds. Both compiled the complete program using the 0.4.1 toolchain with only the cache module recompiled for the candidate. An ordered dictionary cross-checked against upstream on 28 small cases verified longer TTL inputs.

## Removing dummy cleanup

[Round two](lru2.json) compared against contemporaneous fast4. [Minimal](lru-minimal.patch) masked the predecessor write to skip cleanup, yielding 0.967× and 4/12 wins. [Packed](lru-packed.patch) grouped two writes to each node, yielding 1.026× and 9/12. [Warm](lru-warm.patch) kept fast4 steady state and restored old dummy unlinking during warm-up, yielding 1.050× and 8/12. Fast4 medians moved from 1,150.04 to 1,756.93 μs between batches. Absolute times cannot be compared. Fast4 stayed until the small gains receive independent validation.

## Reproduction

Recalculate saved results at repository root or rerun with a Linux 0.4.1 toolchain, new cache sources, upstream engine and timer. Apply each patch separately to clean fast4 sources.

```sh
python3 -B tools/v4_pairs.py --read evidence/v42/lru1.json evidence/v42/lru2.json
python3 -B tools/cache4_blind.py --out evidence/v42/lru-oldstream.json
python3 -B tools/cache4_blind.py --out evidence/v42/lru-retest.json
work=$(mktemp -d)
cc -std=c11 -O3 -Wall -Wextra -Werror -Istdlib -Iruntime tests/lru42.c stdlib/core.c -o "$work/check"
"$work/check"
cc -std=c11 -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer \
    -Istdlib -Iruntime tests/lru42.c stdlib/core.c -o "$work/sanitize"
"$work/sanitize"
python3 -B tools/cache4_blind.py --kit "$KIT041" --engine "$ENGINE" --clock "$CLOCK" \
    --tas "$TAS" --variant stdlib/objects.c --seed 810294756 --out "$work/retest.json"
```
