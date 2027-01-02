# Eight-switch bank J

Keep source, family names, order, seeds, complete tables and these notes with the evaluator. Reset for each device. Return one selected reading at a time for adaptive budgets of 24, 48 and 96. The bank contains no solver and uses no solver scores.

## Interface and verification

Run `from author import tasks` in Python 3.11+. Each call returns a new ordered list of `(family, table)` pairs. For x from 0 to 255 the reading is `table[x]` and the low bit is the first switch. Fixed independent seeds need no external state, files, third-party packages or network.

Use `shasum -a 256 -c freeze.sha256` for the source and the command below for the ordered digest in `validation.txt`.

```sh
python3 -B -S - <<'PY'
from author import tasks
from hashlib import sha256
print(sha256(b''.join(f.encode('ascii') + b'\0' + t for f,t in tasks())).hexdigest())
PY
```

## Design

Each family independently shuffles 24 devices with varied active dimensions, mechanisms, wiring, input polarity and display labels.

| Family | Mechanism | Variations and failure modes |
|---|---|---|
| Gauge | Two loads, three thresholds, no split ties | Weighted sums, interlocks, coupling, absolute deviations, overload wraparound and reversals can violate local monotonicity. |
| Relay | Address contacts choose one of four paths with partially shared inputs | Direct paths, AND/OR gates, conditional flips, majority and feedback addressing can make an inactive bit decisive on another path. |
| Loom | Two parity checks share contacts | Linear controls, local swaps, flips, rotations and controlled XOR sometimes break flip rules only on rare combinations. |
| Shoal | Enabled vertices form components in a hidden graph | Chains, cycles, trees and graphs with extra edges measure largest components, isolated vertices, counts or mergers. Equal populations may connect differently. |

The bank includes low-dimensional controls, global laws, conditional effects and local exceptions. Structural complexity alone cannot predict difficulty. Each output occurs at least 8 and at most 160 times. See `validation.txt` for observed ranges.

## Checks

For each switch, one unequal pair among its 128 edges establishes dependence. In addition to bytewise deduplication, count unordered input pairs with differing readings under each one-bit and two-bit flip. Sort both count lists separately and add the sorted four output frequencies. The resulting signatures are unchanged by switch permutations, polarity reversals and output relabeling. All 96 differ, excluding duplicates under these operations. Two calls must also agree exactly.
