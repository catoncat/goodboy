# Recombining intermediate results from earlier solutions

On the internal course and development set, learning with frozen code added 2 solves, saved 59910 attempts (19.2%) and left errors unchanged. Repeated development use prevents a held-out claim.

| 92 development tasks | Correct | Wrong | Abstain | Attempts |
|---|---:|---:|---:|---:|
| Original cold core |65|7|20|528101|
| Frozen cold |81|2|9|312617|
| Replay only, no insertion |81|2|9|327426|
| Frozen learned |83|2|7|252707|

Sequential course passes were 99/100 with an error on 90. `results.csv` contains stage, index, expression, verdict, attempts and query CPU microseconds. Query CPU rose from 5694 cold to 13097 learned because replay is expensive. The snapshot contains 133 entries in 20744 bytes. Reloading reproduced answers, verdicts and counts in restart.csv. Tasks 12 and 21 changed from skipped to solved in 12462 and 3164 attempts. Task 49 gave −19 at (−20,0) against 0. Task 87 gave 1 at (1,0) against 0. Twelve samples can conceal alternate branches. Tasks 24–28, 36 and 57 were skipped.

## Method

Extract complete subtrees of length 4–47 only from successful answers, once per unique subtree per success. Two tiers use occurrence and internal-node counts. At 384 entries evict stale, low-scoring ones. This run never filled the table. Re-evaluate both variable orientations on each new task and merge with base columns by value. Pair within the small table before expanding grammar layers and fragment-variable combinations. Cold search follows the same steps. Replay-only preserves direct hits while blocking learned column insertion. This supports recombination but does not separate complete solutions from internal subtrees.

Use inverse targets for sums and differences. Products permit any partner where factor and target both vanish, indexing by the largest target magnitude. For extrema, check one-sided bounds and equal-row mask coverage. For nonnegative targets, enumerate signs on two coordinates for absolute sums and differences, then check all rows. Preferring outer absolute value on products with nonnegative observations can extrapolate incorrectly.

Each seed, complete candidate evaluation including remembered, duplicate and failed candidates, inverse partner query, mask classification, mask pair check and zero-factor bucket compatibility check costs one. Charge hit construction separately. Count absolute sum and difference index queries, actual trials and final absolute value separately. Hash insertion, deduplication, index maintenance and ordinary arithmetic are free. Updates visit passed trees only. Maximum recorded attempts were 16000. The longest submission was 25 characters.

## Experiments and replay

See the versioned CSVs, headers and timings in work. v1's one-coordinate product index had many collisions for cold/learned 73/77. v2's mask deduplication and absolute extension gave 78/79. v3's single-row sign index gave 79/80. v4's two-coordinate changes gave 81/83. v5 paired remembered expressions earlier to lower learned attempts from 307562 to 252711. v6 reduced storage. dualtest swapped extrema too, retaining 83 solves but taking 265508 attempts. It was dropped. fast specialized base operations and matched v6 per task in answers and counts. Several changes were grouped. The replay control isolates one variable.

    shasum -a 256 -c freeze.sha256
    nice -n 15 python3 -B practice.py > results.csv
    nice -n 15 sh work/check.sh
