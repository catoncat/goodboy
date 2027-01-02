# Checked decimal parsing experiment

A recursive call in a hot loop triggered an arena checkpoint even though this expression reader allocates nothing. I copied the text-only host kit to a temporary directory and simulated a proven nonallocating recursive call by testing only `d->allocates` in the private frontend. This shortcut is unsound for arbitrary functions with unknown effects and must stay out of production. The main development compiler and fighter sources were untouched.

On Apple M4 a preliminary comparison at 4,000 terms and 40 rounds gave 17.82 ms/request with checkpoints and 11.48 ms without them. Testing two-digit groups, a branchless range test, packed-byte SWAR and repeated single-digit reads in that same pass produced no decisive win. Later comparisons use the private compiler for both arms.

## Candidate

Try the first four digits in a balanced expression. The reader has already checked `text[i]`. A four-byte lookahead requires at least four remaining bytes. Every unsigned byte minus 48 must be below ten. Only then does the cursor move by four. Keep the original scalar loop for short numbers, delimiters and arbitrary-length suffixes. The generator, original text, recursion, round count and checks remain intact. No tokens or parsed values are retained between rounds.

```sh
python3 -B tools/parse4.py build/goodboy --laps 7 --holdout --export /tmp/parse-candidates
```

The script runs with the supplied compiler and never patches it. Use a compiler with a sound nonallocation analysis for a current measurement. Compare `jobs/grouped.boy` and `changes/grouped.boy` in the export directory with their scalar siblings. The script recognizes the exact four-byte prefix if already adopted.

Four variants in one release executable per dialect tested grouping, flattening the multiplication loop and their combination. Each passed 32 ordinary and 38 changed direct expressions, including full cursor consumption, decimal lengths 1–25, unsigned wraparound, 48 nested pairs, no spaces, division order and nested zero divisors. Each also passed 45 ordinary and 24 changed reference questions, including the 24 archived full-size answers. Seven measured batches of five fresh seeds in shuffled variant order gave these median paired speedups over scalar.

| Dialect | Terms × rounds | Group | Flat | Flat + group |
| --- | --- | ---: | ---: | ---: |
| Ordinary | 4000 × 40 | 1.167 | 0.999 | 1.066 |
| Ordinary | 1801 × 17 | 1.053 | 0.995 | 1.135 |
| Division | 4000 × 40 | 1.082 | 1.025 | 1.122 |
| Division | 1801 × 17 | 1.075 | 1.031 | 1.085 |

## Standalone holdout

The four-byte prefix alone was retested using separate release executables, a new seed stream, an additional unseen size and alternating order. All paired answers agreed. The table uses median child user plus system CPU ms/request, including process startup and I/O, with one warm-up and nine measured batches of six requests per arm. Speedup is the median of paired ratios.

| Dialect | Terms × rounds | Scalar | Group | Speedup | Group wins |
| --- | --- | ---: | ---: | ---: | ---: |
| Ordinary | 4000 × 40 | 9.9340 | 8.7518 | 1.116 | 8/9 |
| Ordinary | 2573 × 22 | 3.8427 | 3.4143 | 1.110 | 8/9 |
| Division | 4000 × 40 | 9.8883 | 9.0530 | 1.062 | 9/9 |
| Division | 2573 × 22 | 4.4328 | 4.0965 | 1.103 | 7/9 |

Grouping improved both dialects across both holdout sizes. Flattening alone had little effect. The four-byte prefix adds ten source lines, so its effect on the expressiveness score and official Linux runtime still needs measurement.
