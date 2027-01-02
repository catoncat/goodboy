# Reglazing ceramic tiles

One unknown tile has a cracked glaze. Repairing an intact tile only costs time. Lamps indicate whether a remaining crack lies in a pigment-dependent set. Sets may overlap and lamps can fail. After repair all tests are negative. Guarantee completion by the deadline for every start and minimize worst-case exposures.

## Interface

- `model.boy` defines the rules. Arguments are tile count, pigment configuration, deadline and recoding flag.
- Headerless `cases.tsv` gives ID, optimal worst-case query count (−1 for infeasible), then solver arguments. Never pass the first two fields.
- Adjacent rows are paired. Recoding reverses starts, rotates action numbers in reverse and renames every command and reply. Optima agree but ties may differ.
- Zero-based repair costs are 3, 4, 2, 3, 2, 4, 3, 2. Five lamp costs are 1, 1, 1, 2, 2. Clip the judge's `LIGHTS` sets to tile count. Failed lamps always return negative at unchanged cost.

## Independent check

Keep the set S of still-possible cracks. Already repaired states impose no constraint because actions remain legal, costs are fixed and tiles cannot be damaged. Empty S costs zero.

For query limit k minimize guaranteed completion time. A repair costs its duration plus the optimum after removing its tile. An exposure costs its duration plus the slower reply subset with k−1 remaining. Skip non-removing repairs and non-splitting lamps since they waste time. Each recursion shrinks S. At most tile count minus one useful exposures suffice. Increase k to the first deadline-feasible value or report failure.

The oracle generated values before compilation and is independent of candidate code, ordering and output. Another representation replays standalone policies on each true crack and checks actions, time, completion and worst-case queries. Provide visible replies only after questions. Identical public histories must lead to identical actions. Infeasibility requires exit 3 and no file.

From the root run `python3 -IB tests/practice43/first/holdA/judge.py "$PWD/build/goodboy"`. The table stays unchanged. `--seal` creates one only if absent. This finite noiseless family pairs three tile counts with fixed configurations. Deadlines and recodings are related cases.
