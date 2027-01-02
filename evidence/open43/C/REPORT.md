# Selecting provisional tables with counterexamples

Represent hypotheses as constraints on inputs required to share a color. Each differently colored pair eliminates all partitions merging it. Keeping conflicts separately for each of six color pairs allows output recoding and reconstruction from two simpler binary laws. Inputs compete under switch subsets, flipped counts, local pair counts, residues and XOR translation subgroups. Other candidates use finite-field elimination, modulo-four carries, intervals, recursive splits and integer inequality repairs. Search uses only current observations. Precomputation depends only on the input space.

Approximate description cost counts group addresses and free readings. After 18 fixed probes, fill missing groups, resolve disagreements near the winning cost, flip bits near rare labels, bisect intervals and probe small leaves. Each batch rebuilds candidates. A counterexample can eliminate an entire representation. Observed values always survive. Stability in the note counts identical full tables. Conflict counts cover the most recent batch.

For whole-table accuracy probability p the expected payoff is 5p−4. With no known task distribution there is no check that p exceeds 80%. Screening uses table stability, lack of nearby dissent, group coverage and repeated evidence. Constant, recursive-tree and ordered-inequality models are never accepted. Truncation and missed exceptions can falsely suggest stability.

## Internal validation

The 24 development families each supplied 20 devices from seeds independent of tuning. See `validation.log`.

| Probes | Exact | Unseen | Accepted | Wrong accepted | Score |
|---:|---:|---:|---:|---:|---:|
|24|238/480|87.0%|62|0|62|
|48|380/480|95.0%|306|0|306|
|96|435/480|96.8%|370|1|365|

**Stress exposed the acceptance risk.** Randomly changing one point in an XOR rule on 96 devices gave 0, 0 and 23 exact tables at the three checkpoints. Unseen accuracy was 99.13%, 98.44% and 99.29% while scores were −276, −320 and −252. See `stress.log`. Any unobserved location can change without affecting the trace. Only abstaining everywhere guarantees no loss in the worst case. Structural preferences carry risk on new distributions.

Local Python 3.14.7 import CPU was 58.41 ms. The 96-probe run averaged 9.70 ms with peak RSS 29,048,832 bytes. Callback assertions cover timing, types, range, uniqueness, table consistency and note length. Interleaved reruns agreed. Python 3.11 was not separately tested. See DEVELOPMENT.md.
