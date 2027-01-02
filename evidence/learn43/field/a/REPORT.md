# Short subtrees and inverse lookup

The course yielded 95 correct, 1 wrong and 4 abstentions. The following 92 development tasks used the same 16000-attempt cap per task. No held-out test was accessed.

| Version | Cold correct | Learned correct | Learned errors | Learned attempts |
|---|---:|---:|---:|---:|
| base, original |65|65|7|528101|
| seed, direct insertion |65|56|7|780544|
| meet, layered inverse lookup |77|77|4|536006|
| early, earlier inverse lookup |77|78|4|357989|
| prod, divisibility and folded products |82|83|1|315516|
| order, folded sums and differences first |83|83|1|327439|
| noshift, no coordinate shift |85|85|1|206881|
| final, frozen |85|86|1|204194|

Frozen cold had 1 error, 6 abstentions and 252311 attempts. Learning reduced abstentions to 5 and saved 19.1% of attempts. Query CPU totaled 24425 → 20044 microseconds in a noisy single run. After restart both conditions reproduced each expression and attempt count. Selection on this development set prevents a held-out inference from the single gain.

Direct insertion displaced basic combinations. The final method extracts complete subtrees of length 4–7 only from validated answers, deduplicates and stops adding at 512 entries. Basic layers produce shorter fragments. Longer fragments cost more to expand. The 4100-byte state ended with 66 entries. Re-evaluate with variables swapped, search a small set in reverse and then expand to the general layer. Adding a coordinate to a learned column yields another bound inside absolute value.

Development task 36 changed from abstention to pass without regressions elsewhere. Course task 9 gave y+x². Swapping yielded x+y². Adding x, taking the minimum with y and applying absolute value produced `an++x*yyxy`. Removing the shift still saved work but lost this answer. On task 49 the learned x+y²+1 gave −19 at (−20,0) against 0. The first 12 observations could not exclude this extrapolation. Tasks 24–28 remained unsolved.

Charge one for each initial column, expression constructed and evaluated by `k_try`, inverse lookup by `k_demand`, divisibility filter and bound classification. Charge hit construction separately and count product pairs individually. Bounds use a coverage index over equal-row subsets with one complement lookup. For nonnegative targets, the maximum row gives four signed partners for absolute sums and differences. Charge each bucket probe and expression within it. Index writes and deduplication are memory operations. Updates parse only passed trees.

Replay with `shasum -a 256 -c freeze.sha256` and `nice -n 15 python3 -B practice.py > repeat.csv`. The versioned .h, .csv and .txt files under logs contain code, raw data and summaries. CSV fields are group, index, expression, verdict, attempts and query microseconds.
