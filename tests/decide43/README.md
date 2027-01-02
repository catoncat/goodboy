# The observatory's last observing window

One [Goodboy program](../../examples/observatory.boy) chooses among five actions on a simulated telescope. Under clear skies, calibrate if tracking is unlocked. Once locked, choose a burst for a transient or a deep exposure otherwise. Under cloudy skies, take a flat frame if the flat-field lamp works and a dark frame otherwise.

The author declares when each action is permitted and how long each of four measurements takes. The compiler selects the order. Input rows give sky clarity, tracking lock, transient signal, lamp availability, and remaining time. A reading of 0 means unknown and queryable, 1 means false, 2 means true, and 3 means unknown and currently unavailable. Each call returns a certified action, a question, or `?` alone. Supply the actual reading in a new snapshot to continue.

Run from the repository root.

```sh
make -s -j1 kit
printf '0 0 0 3 2\n0 0 0 3 3\n0 0 0 3 6\n2 0 0 3 4\n2 2 0 3 3\n2 2 2 3 0\n' | build/goodboy run examples/observatory.boy
python3 -B tests/decide43/check.py
python3 -B tests/decide43/compare.py
```

The first three rows describe the same unreachable lamp. With 2 time units, no branch can certify an action, so the answer is `?`. With 3 units the program starts with `?locked`. An unlocked telescope leaves time to check the sky and possibly calibrate. With 6 units it starts with `?clear`, so cloud cover can end the search without paying to check tracking. The last three rows continue the third example. Clear skies, a lock, and a transient yield `?locked`, `?transient`, and `burst` in turn. The driver retains no state between inputs.

## Independent checks

[check.py](check.py) works without importing the compiler or reading generated C. It represents evidence as sets of concrete worlds and exhaustively branches on each question. It maximizes the number of worlds with a certified action, minimizes total time across all worlds, then breaks ties by declaration order. All unknown combinations have equal weight. Python defines the observatory permissions directly from the operating rules. The generated tasks construct formulas and corresponding permission sets with complement, intersection, and union. This is an internal evaluation implemented independently from the agreed interface.

- The 4,616 observatory snapshots cover all 256 combinations of four readings, budgets 0 through 15, two over-limit budgets, and eight out-of-range readings.
- From every valid snapshot and budget 0 through 15, the checker feeds back every possible sequence of actual readings. The 20,736 complete traces check action permissions, question availability, total cost, and coverage at every step. They use the same compiled decisions and overlap with the snapshot tests.
- Another 35 generated declarations give 87,032 next-step checks. They cover 1–6 facts, 0–6 queryable facts, partial coverage, equivalent rewrites, precedence, reordered ties, cost trade-offs, and budget saturation. Ten invalid declarations must fail. Fixed and seeded cases replay offline.

## Change one condition on the same device

[compare.py](compare.py) runs the compiled program and compares it against all 24 fixed question orders. A fixed order may skip irrelevant, known, unavailable, or unaffordable questions and stop as soon as an action is known or no answer can be obtained. Each order must serve both budgets. The comparison selects the highest-coverage order in hindsight, breaking ties by shortest total query time.

| Flat-field lamp | Test | Compiler coverage | Best fixed coverage | Compiler query time | Fixed query time |
|---|---|---:|---:|---:|---:|
| Unreachable | 16 truth assignments × budgets 3 and 6 | 12/32 | 12/32 | 84 | 92 |
| Queryable | Same | 28/32 | 28/32 | 108 | 108 |

With the lamp unreachable, the best first question changes with the budget. A separate fixed order for each budget ties the compiler. The comparison isolates the value of changing the order as conditions change. Costs are simulated measurement times. They do not establish a faster compiler, faster physical hardware, or statistical generalization to other domains.
