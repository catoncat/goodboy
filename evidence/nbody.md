# N-body ablation

2027-01-01, Debian 13 ARM64 VM on Apple M4. Racce 0.1.0 compiled only this task with the GCC backend of `/kit/racce release` and `-O3 -mtune=neoverse-n2 -ffp-contract=off -fno-math-errno`. TAS 5.114.514 used its full entry. Both ran single-threaded without frequency locking or CPU affinity. See [arm-fight.json](arm-fight.json) for earlier complete-program measurements.

Each round used CompilerBench `engine/clock.c` to repeat 24 requests of 20,000 steps for at least 0.125 seconds and took the median of the second half. Four rounds alternated forward and reverse order. Times are microseconds. Source token counts use `engine.code.tokens(bare(path))` for the individual file.

| Implementation | Round 1 | Round 2 | Round 3 | Round 4 | Median | Tokens |
|---|---:|---:|---:|---:|---:|---:|
| Original, three-component arrays and nested loops | 1432.77 | 1345.88 | 1338.38 | 1335.79 | 1342.13 | 535 |
| **Selected, separate axes and local velocity sums** | 716.33 | 706.79 | 706.71 | 1342.71 | 711.56 | 568 |
| Unrolled ten pairs and three axes | 713.42 | 693.27 | 708.54 | 695.56 | 702.05 | 659 |
| Unrolled ten pairs, three-component arrays | 694.12 | 700.02 | 712.00 | 770.40 | 706.01 | 629 |
| TAS | 718.38 | 723.58 | 727.75 | 723.67 | 723.62 | — |

The selected variant achieved about 1.89× over the original. Unrolling ten pairs saved another 1.3% for 91 more tokens. The selected variant's fourth-round spike precludes a stable comparison against TAS. It retains all ten interactions and three-dimensional velocities and positions in order without approximate reciprocal square roots.

The selected and two unrolled versions passed GCC and TinyCC. All programs matched 24 [official full-size answers](https://compilerbench.github.io/leaderboards/data/numbers.json) and 56 extra answers bitwise. Extras use official `engine.oracle.nbody` over seeds 0, 1, 9, 2026, 2³²−1, 2³¹, 991234018 crossed with 0, 1, 2, 3, 10, 101, 333 and 2573 steps.

Rerun the selected version from repository root on Linux ARM64 with the Racce toolchain and official timer.

```sh
mkdir -p build/nbody
/kit/racce release build/nbody/app fighters/racce/jobs/aux.ra fighters/racce/jobs/nbody.ra
python3 -c 'for i in range(24): print("nbody", 2774813107 + i * 7919, 20000)' > build/nbody/questions
/fast/clock build/nbody/questions .125 24 10 build/nbody/errors -- build/nbody/app
```

Original SHA-256 `d6fd87a8f73b98c57aa785b275064c96c737388b4ff44846a6735a2b31c8290a`. Selected SHA-256 `de35e537600707dd39482602c32465b364bb63831f4625557c66438cb1bd8345`.
