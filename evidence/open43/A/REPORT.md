# Learning which inputs can share a reading

Changing any unseen input alone preserves the entire measurement trace. Structural assumptions therefore govern extrapolation. For full-table accuracy probability p the expected utility of acceptance is 5p−4, breaking even at 80%. Without a reliable prior, the policy uses auditable empirical thresholds.

## Experiment loop

The first 20 probes cover multiple four-bit projections and favor independent evaluation vectors for quadratic monomials. The four-bit design does not restrict hypotheses, which may depend on all eight bits. Integer bitmaps hold observed inputs by label. Any partition merging unequal readings is discarded.

A projection keeps a subset of switches. More generally, unequal readings at x and y forbid translation by x XOR y. Each additional generator must admit its entire coset over the current subspace. The number of still-admissible translations determines which five search paths survive. Counterexamples can thus yield new coordinates where joint flips preserve the result even though all individual switches matter.

Other candidates use signed counts, periods, modular arithmetic, intervals, branches, priority-ordered subcubes and finite-field elimination. The low bit, high bit and their XOR compete as binary subproblems. Estimated description cost includes the structure and bits needed to fill the partition. Cross-representation comparisons are heuristic. Full eight-bit projection always fits, with neighboring values or zero for gaps.

Probes prioritize unseen groups, disagreements among near-cost alternatives and single-bit neighbors of exception faces. Changing integer intervals trigger repeated bisection. A coverage sequence fills the rest. Each batch reranks candidates and records errors in the previous table. Close competitors, rare readings, long descriptions and recent prediction failures discourage acceptance. Constant guesses and singleton repairs are never accepted.

## Results

The internal main set uses new seed 867391 and 10 devices per class. The stress set uses 12 familiar classes with 4 devices each. Neither measures independent transfer. Accuracy excludes measured inputs. Wrong acceptances are included in the accepted count.

| Set and probes | Exact | Unseen accuracy | Accepted | Wrong accepted | Score |
|---|---:|---:|---:|---:|---:|
| Main 24 |109/220|84.4%|44|2|34|
| Main 48 |174/220|93.5%|141|2|131|
| Main 96 |196/220|95.4%|173|0|173|
| Stress 24 |19/48|82.5%|1|1|−4|
| Stress 48 |27/48|90.8%|29|5|4|
| Stress 96 |36/48|90.5%|38|4|18|

At 96 probes three of four affine functions with isolated exceptions were still wrongly accepted. Ring-neighbor interactions, general thresholds and random tables were also weak. Adversarial cases can yield negative scores.

Local Python 3.14.7, standard library only, one thread at nice 12. Main CPU averaged 15.58 ms per device with a maximum of 41.91 ms. A separate rerun measured 137 ms import wall time, 21.74 ms mean CPU over 48 calls and about 19.7 MB peak memory. Python 3.11 was not separately tested. The policy has no imports, external access or cross-task learning. See `final.txt` and `checks.txt`.
