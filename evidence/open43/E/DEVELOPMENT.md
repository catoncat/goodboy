# Development record

Seeds 0–4 use generators and callback assertions in `trials.py`. Each checkpoint covers 115 devices. Group logs include unseen accuracy.

| Version / data | Exact tables | Utility |
|---|---|---|
|initial.py / v0.txt|16, 21, 29|−8, −3, 3|
|round1.py / v1.txt|47, 75, 94|−10, 26, 44|
|round2.py / v2.txt|53, 72, 89|16, 33, 51|
|Round 3 / v3.txt|60, 85, 98|20, 57, 69|
|policy.py / development.txt|61, 87, 102|29, 63, 74|

The initial method shuffled deterministically and found the smallest consistent projection. All six-bit tables failed at 96. Isolated exceptions often appeared constant. Round one used counterexample constraints, competing explanations and missing-group probes. All six-bit cases passed at 96 but all five decision lists were wrongly accepted.

Round two challenged each conjunction condition, added carry and sparse quadratic corrections and tightened tree acceptance. Optimizing only spacing of the first 14 points left 16 distinct signatures across 256 parity masks. Round three forced span expansion and added affine subspaces and interval quartering. Decision lists still all failed. Following monochrome branches and probing tails recovered four at 96 in the final version. Dual affine channels were hard to distinguish from sparse overrides. Conservatism here reduced acceptance on clean affine cases.

`trace.txt` records final seed 0 errors, acceptance and explanations by checkpoint. Replay with `nice -n 12 python3 -B trials.py policy 1 0 trace`. Main rounds group several changes. See the report for isolated probe ablation.
