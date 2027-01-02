# C2: indexed partners in observation space

Arithmetic roots infer partners at the three largest target magnitudes. Absolute value adds sign choices. For extrema, orient the pair so the first subtree covers the first point. Its first miss must be covered by the second subtree. Both joins use inverted indices followed by full 12-point checks. Search deepens until a short solution appears. This removes the separate residual hash, operator-specific cases and recursive shell search. Count vector generations, arithmetic queries and candidate pair checks. Fewer than three nonzero points may hide product solutions. Abstain for coordinate magnitude over 28 or target magnitude over 1.5 billion.

Two prespecified 240-task synthetic sets mix arithmetic, piecewise rules and repeated subtrees with 12 examples and 116 checks including diagonals and zeros. Explore guided revision. Confirm was opened after selection.

| Set | C1 pass/wrong/unsolved | C2 pass/wrong/unsolved | CPU ms/task C1/C2 |
| --- | --- | --- | --- |
|dev|63/1/0|63/1/0|0.480/0.070|
|explore|188/48/4|188/46/6|0.711/0.550|
|confirm|202/37/1|200/37/3|0.713/0.482|

Rewrite a passed 184 on explore. Delayed index construction, outer absolute value priority and early stopping raised b to 188. Restoring shell inversion in c also passed 188 at higher cost. The compact solver uses b without unused parameters. Confirmation favors C1 when accuracy takes priority.

Source shrank 10,305 → 4,971 bytes and executable 55,064 → 34,024. C1 used libSystem and libc++. C2 uses only libSystem. Confirm peak RSS rose 9,830,400 → 11,042,816 bytes. See `costs.log` and `summary`. Python is used only for evaluation.

Run `sh replay.sh` from the original `second/` workspace. Use `bench.py make` to rebuild inputs and truth. See `.log`, `.out`, `datasets.sha` and `frozen.sha` for raw records and digests.
