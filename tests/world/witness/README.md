# Which records prove the same result?

Given records already in hand, find a cheapest subset that preserves **every
survivor and every exclusion**, even when several candidates fit or none do.
Prices measure disclosure cost. Reading the records is still necessary.

Run from the repository root with the native kit built. The serial verifier
uses only Python's standard library. Both examples also run independently.

```sh
python3 -B tests/world/witness/verify.py
build/goodboy run tests/world/witness/receipts.boy -- 6 5 1 5 0 4  1 1 2 4 4 4
build/goodboy run tests/world/witness/circuit.boy -- 10110010 11101011  2 1 6 2 5 1 3 2
```

Both runs identify candidate 5. Survivor and exclusion bits index candidates.
Record bits index observations. Indices start at zero. With no match, `first`
equals the candidate count.

* Three tabs opened on day 0 or 29 and close on day 30. The six receipts
  give loaves, till, total arrears and three fees. The till alone costs 1.
  Reprice it to 50 and records 2, 4 and 5 cost 10 together. Uniqueness holds
  only among the eight histories. Day 1 gives the same fees as day 0.
* Input and measured parity precede the tick prices. Among seven register
  hypotheses, ticks 1 and 5 identify the output stage stuck low for cost 2.

`panel.boy` runs each predictor once under `trial`. Each record excludes a
fixed set of candidates. `cover.boy` keeps a cheapest witness per union of
exclusions because future additions depend only on that union.

On the same rows, `control.boy` starts a fresh `std.screen` search after each hit and uses
`shrink` to preserve the full survivor set without consulting prices.
The verifier reorders record-price pairs after prediction. Even with masks
`7 3 5 6` priced in descending order `6 5 4 3`, deletion keeps the last two
for 7. Neither can be dropped alone. The first record alone costs 6.

Independent subset enumeration checks all 5,058 Boolean panels with 0–3
candidates and 0–4 records. The exact witness was cheaper in 1,554 cases
under one fixed price vector per panel. No runtime gain follows. The solver
requires separately checkable records and positive additive prices. It uses
`2^N` entries and at most `M * 2^N` visits for N ≤ 12 candidates and M ≤ 32
records. Adaptive questions and general effect order fall outside this
reduction. `trial` isolates state writes but cannot undo I/O or catch a panic.
