# Eight-switch experiments

The initial and frozen versions used the same fresh seeds on 240 internal devices. Each started from scratch. Exactness includes withheld hypotheses. Unseen accuracy covers only unqueried inputs. Scores average over all 240 devices with zero for abstentions.

| Version | Probes | Exact | Unseen | Accepted / wrong | Score | Mean |
|---|---:|---:|---:|---:|---:|---:|
| Initial |24|15|50.49%|22 / 11|−33|−0.138|
| Initial |48|31|54.98%|26 / 9|−19|−0.079|
| Initial |96|78|66.91%|40 / 9|−5|−0.021|
| Frozen |24|120 (50.00%)|85.33%|22 / 0|22|0.092|
| Frozen |48|208 (86.67%)|95.80%|142 / 0|142|0.592|
| Frozen |96|224 (93.33%)|98.08%|199 / 0|199|0.829|

## Designing the next probe

Two different readings rule out any explanation merging their cells. Three constructions exploit that constraint.

1. Test supports, signed counts, periods and shifts. Four bit planes eliminate inconsistent count groups in parallel. Expand only a few low-cost partitions and prioritize empty cells.
2. Forbid XOR differences of inputs with unequal readings as translations. Generate closed subgroups from the remaining translations and use their cosets as cells. Also segment the integer order and probe boundaries inside gaps.
3. Split four readings into three binary questions. Any two independent coordinates recover the table. Search separately for low-degree XOR expressions, sparse combinations, groups and bounded decision trees. Each output can use a different mechanism.

Rerank at 16, 24, 36, 48, 68 and 96. Approximate description size includes groups, holes, terms or leaves. For similarly priced candidates, query points where predicted tables disagree. A fixed shuffle fills remaining probes. A refuted table loses eligibility immediately. A few exceptions may compete again as paid patches, but patched hypotheses are never accepted. Extrapolation errors in notes count from the last internal selection.

## Acceptance and limitations

For complete-table probability p, expected value is 5p−4 with an 80% break-even point. Finite observations without a distribution cannot determine p. Conservative thresholds check coverage, complexity, nearby dissent and recent errors, especially early. Constant and simple binary affine guesses are withheld. Several explanations can miss the same exception.

At 96 probes the frozen policy still missed 16 tables, including 6 random, 6 perturbed or isolated singleton tables with one wrong value and 4 boundary or rare-condition tables. Any unseen reading could change without changing the trajectory. Zero false acceptances applies to this batch only. Development exposed these generators and some fixed functions repeat across seeds. This is internal validation.

## Replay

Run in the output directory. `dev/verify.py` checks checkpoints, unique inputs, types, range, consistency and note length, then replays the first five devices after other tasks and compares traces.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B dev/verify.py policy 6 301
nice -n 15 python3 -B dev/verify.py initial 6 301
```

Local Python 3.14.7 used syntax available in 3.11. Frozen import CPU was 0.200 s. Per-device CPU including callbacks averaged 10.11 ms with a 40.10 ms maximum. Peak RSS was 24,920,064 bytes. The time constraint applies to the mean. Only the validator measures time and accesses files. Shared policy data depends solely on the input space. See the [experiment sequence](dev/notes.md).
