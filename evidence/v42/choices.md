# Three algorithm changes and one rejected flag

Each round changed one main assumption and retained losing samples. Upstream `clock.c` covered at least 24 inputs per invocation in a target 35 ms window. To limit scheduling effects, speedups use median within-round ratios.

## Skipping repeated paths in versioned trees

Keys are only inserted. An insertion-order node identifier hides new children from earlier versions. Duplicate keys advance only the version. Searches in the requested tree return the key on a hit or the last visited key on a miss.

This avoids path copying. A prefix index also shortens dependent parent reads. A binary prefix spans a contiguous key interval. Before the first insertion within that interval, ancestors lie outside it and all interval keys take the same branch at each ancestor. Start at the earliest node in the interval if visible in the queried version. Otherwise shorten the prefix until reaching a visible node or the root. Empty intervals need this fallback because a miss may return a key outside the interval.

[Round one](snap.json) compared one to three index levels. [Round two](jump.json) varied level spacing in one compact loop against 0.4.1 with a nonreturning failure declaration. The chosen 4-, 8- and 12-bit prefixes use a leading 1 to distinguish levels in 8192 slots. Median time fell from 2470.46 to 1300.71 μs, with 9/9 wins and 1.902× paired speedup. Wider indices did not help.

An [independent path-copying tree](../../tests/v4_data.py) covered different sizes, absent zero and duplicates. For `snapshots 1869465083 1`, insert 1013360 then look up 0. Both references return `000f7670`. Using 0 for both a query key and an unvisited sentinel incorrectly returns zero.

## Direct short-key counting

`ShortKey` stores the bit count in the high byte and up to seven nonzero bytes in the remaining 56 bits. The old path copied to a temporary C string and then assembled it again byte by byte. Three candidates pass zero-padded bytes and FNV-1a directly. Packed hashes only used bytes, stream maintains a running hash on append and fast takes seven steps, retaining the preceding hash past the end. Both key interfaces share table and collision logic.

Fast won 7/12 in [round one](word.json). In the [interleaved rerun](word2.json) fast won 21/21 at 1.193× and stream 20/21 at 1.212×. Fast preserved the eight-byte layout and zero-initialized arrays. No significant speed advantage over stream is claimed. The [collection client](../../tests/api_data.py) covers empty, seven-byte and high-bit keys, mixed insertion interfaces and growth.

## Consuming two bytes per transition

Each regex input byte normally depends on the previous state. Bytes with identical masks at every pattern position have identical transitions from all states. Pattern compilation groups equivalent bytes and adds a two-byte table for at most 16 classes and 254 nonterminal states. Two state codes distinguish a match after the first or second byte. Odd tails and larger automata take the single-byte path.

The [comparison](pair.json) including text generation and pattern compilation fell from 2478.60 to 2046.98 μs at 1.216× paired, 15/15 wins. [Differential tests](../../tests/regex42.c) covered all 65536 two-byte inputs for twelve patterns, then varied lengths and offsets, including empty and binary inputs and the 16/17-class boundary, for 1032468 checks.

## Global loop unrolling

The integrated program compared GCC defaults with `-funroll-loops`. In [four short rounds](flags.json) compression won 4/4, parse and Markdown each 0/4 and VM 1/4. The original release options stayed uniform across tasks.

## Recalculation

Run at the research archive root. The fail control retains 0.4.1 with only the nonreturning declaration. Candidate selection uses no task name, timed input or reference answer.

```sh
python3 -B tools/v4_pairs.py --read evidence/v42/{snap,jump,word,word2,pair,flags}.json
python3 -B tests/v4_data.py --arena "$UPSTREAM"
make -s build/test-regex42
build/test-regex42
```
