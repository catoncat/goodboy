# VM stack caching ablation

The selected `two` variant reduced 30,000 iterations from 741.5 to 456.6 µs on Debian trixie ARM64 with GCC 14.2, a 1.62× speedup. Earlier Mac favorite `chunk` gained just 0.1%. After the [single-task comparison](vm3-linux.log), a [three-round full-program test](v3/four.json) reduced the 50,000-iteration median from 1,325.40 to 787.12 µs.

| Linux iterations | Original | Flat switch | Cache one | Batch pushes, chunk | Cache two, two | Original / two |
|---|---:|---:|---:|---:|---:|---:|
| 30,000 | 741.50 µs | 806.07 µs | 678.58 µs | 740.66 µs | 456.55 µs | 1.62× |
| 997 | 23.95 µs | 28.22 µs | 23.81 µs | 23.64 µs | 16.30 µs | 1.47× |
| 50 | 2.07 µs | 2.06 µs | 1.86 µs | 2.02 µs | 1.49 µs | 1.39× |

Every call tokenizes, assembles and executes the input again. One thread runs on a two-vCPU VM. Each group reports medians from 11 alternating trials with fresh seeds and identical checksums required. The original log includes 11 variants. The current script retains five key ones with a default long run of 50,000 iterations. The isolated GCC function shrank from 1,020 to 908 bytes. That does not establish a 112-byte whole-file reduction.

## Counterexamples

Flattening a two-level switch slowed GCC. Caching one top value reduces immediate store-load pairs but binary operators still fetch the second operand. Two local values let binary operators use both directly. Initial pushes shift two placeholder values onto the stack bottom. An array handles deeper values. Each request reassembles text and interprets individual instructions. Branches target original instructions and memory accesses follow program semantics.

The first Mac study found about 1.70× from `chunk`, combining consecutive pushes in one loop with shared refill for other instructions. It used less source and scored well in the historical six-metric model. In the [first Mac log](vm3-mac.log) chosen denotes that candidate. GCC largely erased its advantage. Maintaining two top values directly replaced the loop and shared refill.

Changing only VM in 0.2 under upstream engine/code.py, `two` increased source from 6,277 to 6,310 tokens, eight changes from 431 to 434 tokens and compression ratio from 2.659 to 2.691. Updating just these costs and the 1.62× task gain in the earlier field projection added about 0.029 points to the margin. This excludes changes to total binary size and other timings.

## Independent verification

On Apple M4 with Apple Clang 21.0.0, `two` gained 1.90× on the 50,000-iteration workload, 1.87× on deep arithmetic and 1.47× on frequent memory access. The same Goodboy 0.3.0-dev built both versions. Eight alternating groups used separate processes serving 31 requests each with individual output checks. Median latency including startup and I/O fell from 1.519 to 0.861 ms, about 1.76×. In the [final Mac log](vm3-two.log) chosen denotes `two`.

[Independent tests](../tests/vm3.py) covered base, rot and 20 new programs including depth 27, preserved values across back edges, conditional branches, address 255 and rotations from 0 to 32 bits and beyond. Ordinary release and ASan/UBSan builds passed 240 answers each. The task assumes a fixed valid instruction stream. Arbitrary untrusted assembly requires additional validation.

## Reproduction

Build the local kit at repository root before running these commands. Use `python3 -B tools/vm3.py --emit /tmp/bench.c` to export a standalone C11 benchmark for another compiler.

```sh
python3 -B tools/vm3.py
python3 -B tools/vm3.py --workload deep
python3 -B tools/vm3.py --workload memory
python3 -B tools/vm3.py --release build/goodboy
python3 -B tests/vm3.py
python3 -B tests/vm3.py --sanitize
```
