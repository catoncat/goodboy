# Counterexamples for compiler and application changes

## Allocation in recursive parsers

Early 0.4 treated allocation-free and allocating recursion alike. In `goodboy emit` each parser term saved or restored a region even though recursion only read a byte string and returned two integers. Conversely, a function returning one integer may allocate temporary strings or read a file. Removing all reclamation would exhaust memory elsewhere.

The [compiler](../../compiler/loops.h) tracks call dependencies and propagates known allocations to callers. Recursion alone implies no allocation. If a loop call later proves to allocate, regenerate the affected functions. Two mutually recursive variants differ by `len(show(n))` and return the same answer. Only the one calling `show` needs reclamation. [Regression tests](../../tests/v4_language.py) check generated code and behavior.

A [paired test](effects-mac.json) used the same digit parser. At 4000 terms and 40 iterations, eight alternating runs per variant with eight requests each after one warm-up reduced median child user CPU per request on Apple M4 from 12140 to 7801 μs. Sizes 321 and 7919 improved too. CPU excludes scheduling delays included in upstream wall time.

A loop opening a temporary file and building a local buffer exposed a second issue. Any append used to disable reclamation for the entire loop. The compiler now distinguishes fixed local bindings created this iteration from outer receivers. Mutable bindings, writes to outer storage and references passed to unknown writers remain conservative. A [file test](../../tests/v4_library.py) ran 96 iterations under a 32-descriptor limit with half closed explicitly and the rest by region cleanup.

## Known length expands the available algorithms

The compression task constructs a byte string, encodes, decodes and verifies every byte. Even with reserved capacity, appending checks space and maintains the terminator. `bytes data by i in n { ... yield value; }` fixes length, allocates once, runs in order and rejects values over 255. Variable-length text still uses `Buffer`. See also the [ASCII filter](../../examples/upper.boy).

Appending a word used to create a slice even when immediately discarded. Separating `spell` allows only readers that need the word to create a view. Short appends write directly when capacity suffices and use ordinary growth otherwise. Existing prefixes remain immutable.

## Linux candidates and reverse checks

Every implementation handled real requests and all 24 seeds per round. Upstream clock.c targeted 35 ms wall time for eight alternating rounds per task. Take the second-half median per round and then the median of eight paired ratios. Above 1 favors the candidate. Scheduling and layout make these short measurements useful only for screening.

| Raw data | Main change | Task | Paired speedup | Wins |
|---|---|---|---:|---:|
| [Set 1](parse-linux.json) | v04 to v04b, four-digit prefixes with single-digit tails | parse | 1.145 | 7/8 |
| [Set 2](bytes-linux.json) | v04b to bytes, fixed-length byte strings | squeeze | 1.156 | 6/8 |
| [Set 3](bufs-linux.json) | bytes to spell, eliminate unused word views | regex | 1.085 | 8/8 |
| Set 3 | bytes to append, direct words and short appends | regex | 1.228 | 8/8 |
| Set 3 | Same | markdown | 1.093 | 6/8 |
| Set 3 | Same | json | 1.138 | 8/8 |

[Reverse experiments](prune-linux.json) used append as control, inline with short append only and bytes with both changes removed. Removing direct words slowed regex and markdown while JSON was nearly flat. Unchanged squeeze and parse also varied. Tiny differences are inconclusive. Both changes stayed. [VM results](vm4.md) showed insufficient benefit on reversal and retest.

```sh
python3 -B tools/v4_pairs.py --read evidence/v4/parse-linux.json evidence/v4/bytes-linux.json evidence/v4/bufs-linux.json evidence/v4/prune-linux.json
python3 -B tools/emit4_jobs.py --read evidence/v4/final-emit
```

The [final frontend rerun](final-emit/summary.log) toggled temporary, formatting and operator parsing changes over the same 25 files. Every one of 20 pairs improved. Median frontend CPU fell from 6.748 to 4.283 ms and generated C from 79018 to 53679 bytes. This isolates switches in one compiler. See the [overall study](README.md) for 0.3 and 0.4 development cycles.
