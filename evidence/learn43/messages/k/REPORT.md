# Learning from experimental cards

Only 12 input rows reach the searcher. `check.py` rechecks 128 rows. Both sets informed development. These scores exclude formal exams and full-domain validation.

| Input | dev pass/wrong/skip | new pass/wrong/skip | Total attempts |
|---|---|---|---:|
| Original |81/7/4|108/1/11|1181572|
| Empty |76/6/10|105/1/14|1195716|
| Random |76/6/10|105/1/14|1195716|
| Shuffled |76/6/10|105/1/14|1195716|
| strong + start.db |75/6/11|105/1/14|1182864|

`make.py` reads no tasks. It tests one- and two-layer arithmetic on two integers, discards degenerate and duplicate relations and drops the generators. Each of 39 cards has 32 signed-byte triples, totaling 3744 bytes. Random cards match the format. Shuffles independently permute each card's results. The 11327-byte `receive.c` uses basic search functions from core.h and strong.h without reading buckets.

Cold startup searches 2860 syntax candidates in both directions for forward explanations and preimage coverage. It allows two inverse expressions and wildcard coordinates. The original message yielded 35 plans. All controls yielded zero and continued ordinary search. Each task chains inverses, uses the sparsest row for partner lookup and verifies via the forward program. The grammar, index, scheduling and synthesizer were predefined. Specific inverse programs and paths were discovered. Inverses inferred from finite samples may be incomplete. No advantage over built-in inverse rules or general invention ability has been established.

Run `nice -n 15 sh replay.sh` to regenerate, compile, compare and replay new task 43 from cold. In `work/example.log`, adding max(x,y) back to z, dividing by y with zero rows relaxed and matching 1−x+abs(y) yielded `-*+-1xayymyx` from two rules in 14755 attempts. For dev task 50, plan 34 discovered a two-branch inverse and reconstructed `a-*-xy+yxx`. On dev 36, `m--ax*yyxay` fit only the observations. New 7 exhausted its budget.

`work/round1` through round8 preserve iterations. Initial new scored 103 against 104 empty. Narrowing the frontier lost more tasks. Later revisions cut duplicate sign lookups and expensive derivations, retained ordinary expansion and narrowed first-round inversion. The final version gained 8 passes and 1 wrong answer over empty. A separate course check scored 97/100. Selection is biased toward the development sets.

Cold learning took 92001 candidate vector comparisons plus coverage pairing. The full new batch including startup used about 0.06 CPU seconds and peak RSS 3260416 bytes. See `work/time.log`. Construction, scoring, preimage retrieval, index lookup and whole-program verification on each hit count individually. Index maintenance, within-bucket matching and arithmetic are not charged separately. No extra observations. The cap is 16000 and work contains per-task results.
