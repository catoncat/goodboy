# Counterexample-guided probing and coverage-based acceptance

`learn(ask,emit)` in `policy.py` fixes only input indices, features and tie order. Every device starts fresh. The solver uses integer bitsets, enumeration, recursion and elimination, with no training, persistent state or external calls.

## Frozen validation

Each checkpoint covers 23 internal classes with 8 new seeds (101–108), or 184 decisions. Exact counts include all submissions. Unseen accuracy covers 232, 208 and 160 remaining positions. Utility is accepted correct minus four times accepted wrong.

| Probes | Exact | Unseen | Accepted | Wrong accepted | Utility | Fixed probes, exact / unseen / utility |
|---:|---:|---:|---:|---:|---:|---:|
|24|101/184|87.5%|44|1|+39|95 / 87.1% / +35|
|48|136/184|94.2%|105|4|+85|112 / 92.8% / +78|
|96|160/184|96.6%|121|1|+116|125 / 95.2% / +74|

Wrong acceptance totaled 6/270. At 24 the failure involved combined affine conditions. At 48 they involved multiplexing, combined affine conditions and sparse triggers. One sparse trigger remained at 96. Development families were reused with artificial weights and some repeated formulas. At 96 random tables had 23% unseen accuracy and parity with two flips had 99.4%. Neither family produced a single exact table.

## Algorithm

1. Any unseen position admits two tables differing there alone. Without a distributional assumption, separate falsifiability, description cost and acceptance.
2. Start at both extremes. The first 14 probes expand the binary linear span and then spread by Hamming distance. Select the cheapest independent pair among low bit, high bit and their XOR. Also test direct four-valued explanations with shared support.
3. The support must hit each input XOR difference giving unequal readings. Enumerate supports through six bits and fill holes with branching trees or alternatives. Other methods cover seven and eight bits. Candidates include counts, distance shells, periodicity, intervals, conjunctions, affine subspaces, parity and quadratics. Discovered parity forms suggest carry terms. XOR residuals expose sparse quadratic corrections. Rebuild each batch and invalidate conflicting predictions.
4. Rank by estimated description length including selected bits, cells, branches and coefficients. Probe disagreements of close candidates, uncovered groups, rank-increasing points and decision-chain tails. Remove filled groups immediately within a batch. Checkpoints for refitting are 14, 19, 24, 34, 41, 48, 64, 80 and 96.
5. Positive utility needs over 80% probability of whole-table correctness. No calibrated probability is available. Conservative filters use coverage, competitor margin, compression margin, smallest class size and recent prediction failures. Constants, complex trees and pure dual affine channels susceptible to hidden exceptions may be withheld. Coverage is conditional on the representation.

## Replay

Run in the output directory. The fixed control changes only probe selection after the first batch. See `validation.txt`, `fixed.txt`, `verification.txt` and DEVELOPMENT.md.

```sh
shasum -a 256 -c freeze.sha256
nice -n 12 python3 -B verify.py
nice -n 12 python3 -B trials.py policy 8 101
nice -n 12 python3 -B trials.py ablate 8 101
```

Local single-threaded Python 3.14.7 import used 20.754 ms CPU. Validation averaged 13.697 ms per device including checks. Reversing and replaying 47 devices reproduced all inputs and submissions and passed protocol checks, averaging 14.916 ms with peak RSS 19.41 MiB. Only 3.11-compatible APIs were used. No separate 3.11 run was made.
