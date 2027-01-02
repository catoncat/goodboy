# Six sets of interventions

Both development sets informed iteration. The search process received only the first 12 rows. `bench.py` checked expressions and int64 bounds on all 128 rows. No sealed exam or full-grid results are included.

| Condition | Course passes /100 | dev pass, wrong, abstain /92 | new pass, wrong, abstain /120 | dev / new mean attempts |
|---|---:|---|---|---|
| Original |99|84, 3, 5|105, 1, 14|5450.5 / 7071.2|
| Empty |95|80, 3, 9|105, 1, 14|5868.1 / 7026.6|
| Random |95|80, 3, 9|105, 1, 14|5868.1 / 7026.6|
| Shuffled |95|80, 3, 9|105, 1, 14|5868.1 / 7026.6|
| Strong baseline start.db |95|75, 6, 11|105, 1, 14|5186.2 / 5881.1|
| Original without rewiring |97|80, 3, 9|105, 1, 14|5650.2 / 6985.6|

The message gained 4/212. Of 9 gains over the strong baseline, 5 came from the shared searcher. On new, task 22 moved from skipped to solved and 43 from solved to skipped. Extra inverse queries displaced later expansion. Task 20 produced `+x-+yx*xx`, fitting observations but failing verification. Cross-distribution transfer remains unproven.

## Search changes

`make.py` reads no tasks. It writes six blocks of 64 signed-byte triples, totaling 1152 B. They record two inputs and one response from addition, subtraction, multiplication, maximum, minimum and absolute value without names, programs or IDs. Random controls sample independently in the same layout. Shuffles permute responses within each block to preserve marginals. Neither control induced useful laws. Both matched empty output task by task.

The 10095 B `receive.c` fits short prefix expressions and covering surfaces Z=aU+bV+cUV+d on startup. It connects one experiment's response to another's first input, sets the second to zero and refits the point cloud. Six blocks produced 22 distinct forward forms. Each surface induces an exact-division query for V. A zero denominator admits either all values or none. Union within rows and intersection across rows give partner candidates. The forward form verifies them. Coverage is necessary only. Finite samples and a five-partner limit can miss solutions. The fitting language, rewiring and index interpreter were predefined.

See `work/replay.in`, `.trace` and `.out` for dev task 50. Rewiring subtraction and absolute value yielded V=U+Z or U−Z, with independent choices per row. Given U=x the solver found `V=*-xy+yx`, returning `a-x*-xy+yx` after 11349 attempts and passing all 128 rows. No message encoded this composite relation. Disabling rewiring removed all four dev gains.

## Replay and costs

Run `sh rerun.sh`, then `nice -n 15 python3 -B ablate.py`. See `work/final.log`, `work/final-*.tsv`, `work/ablate.log` and traces. Full expansion overflowed the v1 index. Both original and empty scored 69/91 on the two sets. Narrowing in v2 gave 72/92. Reordering in v3 and v4 gave 84/99 and 79/103. The final solver adds sparse pairing and replaces hand-specified composite responses with rewiring. The work directory retains old sources and results.

Charge 1 per seed, column construction or verification, column score and vector partner query, including failures. Like the baseline, indexing and per-row masks within a vector query are not separately charged. Cap 16000 per task. Shared paths use bucket and signed_join from strong.h without reading the 42-byte experience. Cold induction uses no tasks and is excluded from per-task counts. It took about 0.022 CPU seconds. A separate 312-task run including startup took about 0.23 CPU seconds at around 14 MiB peak resident memory. There is no cross-task learning.
