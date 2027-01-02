# Independent stress bank K

Import `author` in Python 3.11+ and call `author.tasks()` for 96 `(family, table)` pairs. Each short ASCII family name covers 24 devices. Bit j of x controls switch j. The reading `table[x]` is an integer from 0 to 3. Devices are independent with a fixed shuffled order. Only the standard library is needed, with no external data, persistent state or network.

## Evaluation

Expose one device and budget at a time. Family names, order, code, checks and unseen readings remain with the evaluator. At checkpoints 24, 48 and 96, track predictions. Logging each hypothesis, prediction and probe rationale before revealing a reading allows study of active falsification. Reset between devices.

## Construction and limits

The families use group voting with exceptional reconsideration, carry and borrow between coarse and fine scales, local pattern propagation along lines and joint activation of parity checks. Each has four variants, varying thresholds, scales, geometry or coupling. Omitting one real process gives a simple model correct on 192–248 of 256 inputs per device. All deviations follow rules without independent noise or pointwise corrections. This measures how misleading the structure can be. No solver established difficulty or active-discovery performance.

A changing reading in any of the 128 pairs per switch establishes relevance. Sorted four-label frequencies and sorted changing-edge counts over eight directions are invariant under rewiring, polarity reversal and output renaming. All signatures differ. Parameters expand independently per device without cross-task screening.

## Verification

Run here with assertions enabled. The output contains no timestamps.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -I -B -S author.py | diff - validation.txt
```

The ordered dataset digest hashes the concatenation of the ASCII family name, a zero byte and 256 reading bytes for each device. `freeze.sha256` covers the source separately.
