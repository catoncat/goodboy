# Probe design revisions

1. In `trace.py`, repeating a unit perturbation against another background changed the first output slope from 0 to 2 for public world 2, action 0. Fixed differences gave way to per-output affine checks.
2. The first version passed every public task but solved only 17, 12 and 7 on `stress.py` worlds 4, 5 and 7. Pair coverage replaced single-column balance. Inverse permutations and piecewise fits were added.
3. World 8 still scored 12. Equality never triggered in the first 14 probes for action 0. A diagonal intervention returned 6 against predicted 0. World 7 dropped back to 11 because action 3 chose an accidental table on columns 0 and 1. Testing low-parameter splits before accepting a full table prompted a rerun across nine groups and ablations. See `results.txt`.
