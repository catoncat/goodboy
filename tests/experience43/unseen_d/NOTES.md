# Set D · Data cleaning and event sequences

Run `python3 -B tests/experience43/unseen_d/make.py`. Standard output contains one task per line, numbered from 1 below. Each task independently renames every state and shuffles the operation order. The solver sees numeric transition tables and final targets. The commands used to generate a target are hidden and any sequence with the same effect is valid.

## Lines 1–12 · Shortening database updates

A row consists of three nullable Boolean fields, with 27 possible values for the row. One deployment step updates the whole table, assigning a single field and preserving the others. Commands use three-valued AND, OR and NOT, or COALESCE to take a second column when the first is null. Given the net effect of a series of updates, find the shortest equivalent sequence. Lines 2, 5, 8 and 11 constrain only rows in which the second column starts non-null. The model covers pure row-local updates. It excludes cross-row constraints, concurrency and SQL transaction behavior.

## Lines 13–26 · Shortening audit event replays

Each independent listener expects an ordered sequence of events. It ignores unrelated events and tracks the length of its completed prefix. Completion is permanent. One broadcast affects all listeners and must produce the specified progress from every possible checkpoint. The symbol space is the disjoint union of all listeners' progress states. Applying the same broadcast to every symbol avoids enumerating a Cartesian product of joint starting states.

Lines 13–24 use seven listeners each. Lines 25–26 model cancellation in a smaller system and require the first listener to restart after one event has already been recorded. Broadcasts only preserve or increase progress, so both requests are infeasible. Both searches exhaust the space within the limit.

## Checks before freezing

The shared `judge.reference` and `judge.replay` supplied the optimality and replay checks. Lines 1–12 have shortest lengths 4–8 and visit 64–1,390 complete mappings, counting the initial mapping and first match. Lines 13–24 have lengths 6–8 and discover 863–13,069 mappings. The two negative cases exhaust 423 and 530 mappings respectively. Initial broadcasts of length 8–10 produced some oversized problems. All positive broadcast cases therefore use 7 or 8 steps and the two negative cases use four listeners. Selection did not use solver performance or other task sets. These results cover only the finite deterministic systems in this set, with repeated structure within families.

Standard output contains 11,920 bytes. Its SHA-256 digest is `eeca1f1abf79ec4b71abf38b879954a70e847e939c13f693552b4b3447532dab`.
