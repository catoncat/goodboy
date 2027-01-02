# Rechecking public cave maps

These Google Code Jam 2012 maps and earlier results were public before development. Reuse maps, converter and judge from `tests/transfer43`. Of 261 caves on 40 maps, 125 targets across 19 maps fit the 2–64 cell limit. Apply one trained `memory.txt` to originals and `edit 64` rewrites. The 123 changed and two unchanged inputs remain paired observations.

## Failure without a branch switch

At 50,000 reads, g0 chose 122 on demonstration 1.9.3 and found the shortest universal cave route after one counterexample and 335 reads. After rewriting it retained 122 but needed five counterexamples and returned unknown after 49,996 reads. Gate 4 chose 449 on both and returned the same shortest word after 2,412 and 4,618 reads.

No gate changed branch across either budget. Gate 0 matched gate 1 in branch, result, reads, attempts, rounds and counterexample order. Gate 2 matched fixed 124, gate 4 fixed 449. Each cave has one target, so gate 4's distinct target count times largest target frequency minus total starts is always zero. These scores do not demonstrate dynamic switching.

### Exact answers verified on the original grid

Each entry gives original → rewrite, then gains and losses out of 125. No wrong answers occurred. Remaining responses were unknown.

| Policy | 50,000 reads | 2 million reads |
|---|---|---|
|0|83 → 70 (+0 −13)|98 → 79 (+0 −19)|
|124|99 → 86 (+7 −20)|104 → 96 (+7 −15)|
|167|100 → 83 (+1 −18)|109 → 91 (+1 −19)|
|338|112 → 112 (+0 −0)|119 → 119 (+0 −0)|
|456|109 → 109 (+0 −0)|117 → 117 (+0 −0)|
|g0|100 → 85 (+6 −21)|105 → 92 (+5 −18)|
|g1|100 → 85 (+6 −21)|105 → 92 (+5 −18)|
|g2|99 → 86 (+7 −20)|104 → 96 (+7 −15)|
|g3|99 → 83 (+1 −17)|108 → 91 (+1 −18)|
|g4|110 → 110 (+0 −0)|117 → 117 (+0 −0)|

Reads include solving preparation and verification even for unresolved cases. They exclude training, rewriting, gate computation from target metadata, independent judging and process overhead. No timing was recorded. At 50,000 across both forms, 338 used 2,144,319 reads and g4 used 1,688,389. Attempts or rounds changed on nine and eight pairs respectively.

### Additional controls

After inspecting results add fixed 49, 160 and 449. Hold ranking constant while toggling merging of states equivalent for all future goals. At 50,000, 160→449 raised originals 98→110 and rewrites 83→110. Of 12 and 27 gains, 10 and 20 proved impossibility. For 49→338 the changes were 94→112 and 88→112. For 167→456 they were 100→109 and 83→109. None of these pairs lost a case at either budget or representation. Merging explains much of the gain here, though on original 1.9.3 switching 160→449 raised reads from 1,133 to 2,412.

## Verification

Collect all predictions before exposing official answers to the judge. Reconstruct starts from each grid and check official counts and feasibility. Replay feasible short words from all starts and verify shortest lexicographic order by independent BFS over possible position sets. Verify impossibility against official results. Reuse four length bounds from `unresolved.csv` and independently prove minima of 17, 18, 21 and 23, beyond the interface limit and unresolved by all policies.

Track 54,857 reachable synchronized pairs from every identically named original state. All observable targets agree, original obligations persist and new starts are unconstrained. Official impossibility and original minimality thus transfer. Replay every positive answer on its submitted table too.

The generic checker `tests/experience43/judge.py` tracks transformations of all cells. Its `generic_exact` count excludes 43 unresolved originals and 52 rewrites. Grid checks use position sets for positives and official infeasibility for negatives. Any definite answer lacking a grid certificate fails.

## Reproduce

Run sequentially with repository root, frozen executable and output directory. No training, network or timing is involved.

```sh
python3 -B run.py "$ROOT" "$MODEL" "$OUT"
```

- [Predictions](out/predictions.csv) cover 6,500 runs of ten primary policies and three later controls.
- [Summary](out/summary.csv) gives unknowns, reads and differences from 0, 124, 167 and g0. `left` counts left branches.
- [Pairs](out/pairs.csv) record gains, losses, flips, effort changes and reads.
- [Ablation](out/ablation.csv) isolates merging under equal ranking.
- [Proofs](out/proofs.csv) include short words, official impossibility, generic results and verification size.
- [Run log](run.log) records local binary, memory and input digests. Binary hashes may differ across machines.
