# Native incremental parcel charges

The [first frozen compiler](freeze.sha256) ran the [development protocol](protocol.md) serially on macOS 27.3 ARM64 with Apple Clang 21.0.0. Automatic and explicit aggregates produced byte-identical release executables. Against batch recomputation, paired whole-process CPU speedups were 1.663× for appends, 1.302× for random undo and 1.032× for frequent rollback. No stable gain appeared over handwritten incremental code.

## Generated computation

The [source](../../examples/parcels.boy) sums `w[i] × (w[j] + 1)` for i < j modulo 2³². Each line starts empty. Digits append, `-` undoes the latest item if present, and `?` and line end each emit the current charge.

| CSV | Build | CPU µs | Wall µs | Binary bytes |
| --- | --- | ---: | ---: | ---: |
| hand | [Handwritten incremental](../../tests/native43/parcel-hand.boy) | 115,256 | 79,317 | 74,480 |
| batch | Source with `--history=batch` | 117,170 | 82,649 | 74,512 |
| native | Default inference | 111,359 | 75,879 | 74,512 |
| direct | [Explicit aggregate](../../tests/native43/explicit.boy) with `--history=source` | 106,495 | 75,645 | 74,512 |

The `--explain` output shows an inferred total weight M absent from the source. Both generated paths maintain M and charge T. Append x first adds M × (x+1) to T and then x to M. Undo restores M before subtracting that charge. Active events each require another u32 for undo. Both generated executables had SHA-256 `da0d69040b5641142f7a0c48d5f465abac9ed18c10f865312f5a3c7fb75c849f`. Build figures are single user-plus-system CPU and elapsed measurements, excluded from runtime.

## Correctness and wraparound

The [oracle](../../tests/native43/oracle.c) maintains total weight, squared weight sum and position-weighted sum. It also checks direct pair summation up to depth seven. Exhausting lengths 0–7 over `1234?-` plus one eight-character input gave byte-identical results on **335,924 lines and 716,640 answers**.

The three incremental variants passed another 369 answers on three long inputs, the longest 196,662 characters. Starting with 20,724 copies of weight 4 and appending, undoing and reappending gave 4,294,634,520, 81,704, 4,294,634,520 and 81,704. Other cases included undo past empty, fresh appends, mixed weights and interleaving. Batch recomputation after each edit was excluded from long inputs.

## Small batches

The [benchmark](../../tests/native43/bench.c) uses digits 0–9, seven batches per distribution, 12–20 lines per batch, 160–230 edits per line and a query every 6–10 edits. Random undo probability is about one third. Frequent rollback alternates runs of appends and undos. The 21 batches contain 343 lines, 67,149 edits and 8,244 explicit queries. Independent reverse summation checks all outputs.

One verified append-only warm-up per binary is excluded. Execution order rotates and reverses every two batches. Startup, I/O and computation count. Input generation and verification are outside timing. Runs use `nice -n 15`. The [CSV](watch-runs.csv) contains all 84 samples.

| Workload | Variant | Median CPU µs | Median wall µs | Paired CPU ratio | Paired wall ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| Append | hand | 2,172 | 2,963 | 1.035× (4/7) | 0.995× (3/7) |
| | batch | 3,390 | 4,414 | 1.663× (7/7) | 1.482× (6/7) |
| | native | 2,384 | 3,281 | — | — |
| | direct | 2,143 | 3,054 | 0.977× (3/7) | 0.977× (2/7) |
| Random undo | hand | 2,128 | 2,949 | 1.024× (4/7) | 0.964× (3/7) |
| | batch | 2,916 | 3,827 | 1.302× (6/7) | 1.209× (6/7) |
| | native | 2,358 | 3,308 | — | — |
| | direct | 2,097 | 2,972 | 0.937× (2/7) | 0.952× (1/7) |
| Frequent rollback | hand | 2,136 | 2,953 | 0.976× (3/7) | 1.028× (5/7) |
| | batch | 2,137 | 2,951 | 1.032× (5/7) | 1.033× (6/7) |
| | native | 2,121 | 2,770 | — | — |
| | direct | 2,479 | 3,387 | 1.013× (4/7) | 1.048× (4/7) |

Ratios are medians of seven per-batch control/native quotients. Parentheses count native wins. Dividing marginal medians can reverse the comparison. Frequent rollback shortens the histories requiring recomputation. Even identical direct and native binaries differed by about 6% in paired random-undo CPU, so small gains are inconclusive.

## Replay

Set `GB` to the first frozen driver and run the [script](../../tests/native43/watch.sh) from the project root. The measured `goodboy-cc` had SHA-256 `e941fc019dabff24e88ddc31ff7f43ca1c962c63787b535c79cfe19474b80026`. Omitting the second argument uses the current `build/goodboy`.

```sh
D=$(mktemp -d)
nice -n 15 sh tests/native43/watch.sh "$D" "$GB"
cmp "$D/native" "$D/direct"
cat "$D/build.csv" "$D/checks.csv" "$D/summary.csv"
```

The script refuses a nonempty directory. It leaves generated C, plans, inputs, expected and actual outputs, build records and `runs.csv` in D. Seeds fix the inputs. Timings vary with hardware and load.
