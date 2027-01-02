# Five-body simulation in 0.3

2027-01-01, Apple M4, single-threaded. Apple Clang 21 on macOS and GCC in an ARM64 Linux VM favored different variants. [Initial full-program timings](v3/first.log) were 710.3, 652.5 and 653.3 µs for original and the first and second fusions. Version 0.3 selected the simpler [first fusion](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/nbody.boy). In [three rounds](v3/four.json), 0.2 measured 711.35 µs and 0.3 measured 652.02 µs.

## Counterexample

Each time step visits ten pairs ordered by lower index i. After i's last pair no later interaction needs its position. Updating it immediately saves a pass in principle. Yet the time rose from 447.4 to 674.4 µs. Clang had fully unrolled the original but retained two nested loops after fusion.

A compact version stored position and velocity in two 5×3 arrays and shared an axis loop. Only four of five outer iterations enter the inner loop. Changing the upper bound from 5 to 4 reduced time from 656.1 to 449.4 µs, near the original, while cutting source from 568 to 486 tokens. Each step still runs ten interactions and five three-dimensional position updates in order. The columnwise alternative also preserves the order of increments received by each body.

| Candidate | Tokens | In-process µs/task | CLI µs/task |
|---|---:|---:|---:|
| orig, original | 568 | 447.4 | 491.6 |
| direct, write velocity array directly | 536 | 446.7 | 485.4 |
| fused, early position update | 559 | 674.4 | — |
| soa00, axis arrays including empty row | 486 | 656.1 | — |
| soa004, skip empty row | 486 | 449.4 | 492.7 |
| dot1, sum squares incrementally | 478 | 462.5 | 514.7 |
| aos004, one record per body | 513 | 444.4 | 483.4 |
| aos00j, columnwise records | 510 | 451.6 | 494.6 |

Single-file token counts use official o200k_base and ASCII source tokenization. The vocabulary SHA-256 matches the [official tool](https://github.com/CompilerBench/leaderboards/blob/main/engine/code.py). Project compression ratio and binary size also affect overall scores.

## GCC reversal

The [15-way Linux GCC run](orbit3-linux.txt) used the same generated files and randomized order as the [macOS run](orbit3-search.log). Values are nine-round medians in µs per task.

| Action | macOS Clang | Linux GCC |
|---|---:|---:|
| orig, original | 449.6 | 681.5 |
| direct, remove local velocity | 446.0 | 746.5 |
| fused, early position update | 681.6 | 628.8 |
| soa00, axis arrays including empty row | 646.8 | 724.3 |
| soa004, skip empty row | 449.8 | 724.2 |
| aos004, body records | 440.7 | 1064.8 |

On target GCC early updates won every round, reducing median time by 7.7% and saving 9 tokens. Skipping the empty row barely affected GCC. Records improved Clang slightly yet took 56% longer on GCC. Host-only selection would miss the target winner.

The first full-program variant only fused loops. The [second](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/tests/orbit3-fused-norm.boy) also extracted an inline three-axis squared sum and updated positions directly from velocity assignments. The fighter row of its [observation test](orbit3-alt2-mac.log) identifies this variant. Both passed bitwise checks. Their respective SHA-256 digests were `3d9df3ae9d3a3fb041a7bb903cf0787e9a710d8e11ff2064c0d718501e1aa8df` and `7bf564bf6b426bf01a5ae412dc912d2404d43ad3bae9c8036e1e5bd69cbe6ba8`.

## Two checks

- [Fifteen candidates](orbit3-search.log) and a [smaller rerun](orbit3-mac.log) used one warm-up and nine randomized rounds, each with the same 24 seeds at 20,000 steps. Report median round means. Compile with `-O3 -ffp-contract=off -fno-math-errno`. Check every final answer. A separate observer compared positions, velocities, masses and total energy, 36 doubles. All 24 official inputs and 224 boundary or random cases matched bytewise, including 0, 1, 20,001 and 65,537 steps.
- [CLI checks](orbit3-cli.log) launched each version separately per round including I/O. Development and release each checked 171 requests including 24 official inputs. Release ran 56 fresh seeds per round in nine randomized rounds after one warm-up.

A [rejected variant](orbit3-plane.log) exploited initial planarity z=x/16 and vz=vx/16 while still computing all three-dimensional pair distances. Scaling x reconstructs z in the normal binary range, but subnormals break equivalence and no reliable speedup appeared. This assumption stayed out of the candidate.

## Reproduction

Build the kit at repository root and run `python3 -B tools/orbit3.py`. The script compares states before timing uninstrumented versions of the [frozen original](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/tests/orbit3-original.boy), [tensor variant](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/tests/orbit3-tensor.boy) and current entry. Use `--candidate FILE.boy` to replace the fighter row without editing entry sources.

For another machine, copy both C files from `python3 -B tools/orbit3.py --emit NEW_DIRECTORY` and run the commands inside it. Both tests use actual Goodboy frontend output. Apply the following target flags only on ARM64 GCC.

```sh
for name in states orbit3; do
    gcc -std=c11 -O3 -march=armv8-a+crypto -mtune=neoverse-n2 \
        -ffp-contract=off -fno-math-errno "$name.c" -lm -o "$name" && "./$name" || exit 1
done
```
