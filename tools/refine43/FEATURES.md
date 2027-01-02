# Root probes

Only `features.boy` is needed by the learner. Use `ap_enrich(c,root)` on
the non-empty root from `ap_initial`. The first five entries copy `ap_info`.
All other entries are integer ratios multiplied by 64 and rounded down,
with zero for an empty denominator.

Let n count distinct root states and m count retained actions. A usable edge
is enabled and affordable. A joint action has usable edges for every state
and is either entirely silent or entirely observed. A split is a joint action
with at least two distinct replies.

| Index | Quantity |
|---|---|
| 5 | Usable edges / (n × m) |
| 6 | Joint actions / m |
| 7 | Minimum usable actions for one state / m |
| 8 | Unchanged state edges / usable edges |
| 9 | Transitions into any root state / usable edges |
| 10 | Novel destinations / size of union of roots and destinations |
| 11 | Distinct destinations / usable edges |
| 12 | Sum of (usable edges − distinct destinations) per action / usable edges |
| 13 | Maximum fraction of states collapsed by any joint silent action |
| 14 | Nonidentity permutations of the root / joint actions |
| 15 | Splits / joint actions |
| 16 | Maximum fraction excluded even in the largest reply group of a split |
| 17 | (Joint classes of state-preserving splits − 1) / (n − 1) |
| 18 | Splits moving at least one state / splits |
| 19 | Joint actions whose cost varies by state / joint actions |
| 20 | Mean worst cost of a joint action / deadline |

Destinations in these counts use structural equality of State, ignoring
time and replies. The joint classes ignore combined observation costs.
These features serve only to select heuristics. They certify no dominance,
merges, feasibility or policy equivalence.

The probe calls step exactly n × m times, charging both inspected and
misses in full. It uses private O(n × m + n²) storage and does not publish
edges, states, or answers. State and reply hash collisions use exact equality.
Worst-case collision chains can raise comparison cost.

## Independent cross-check

From the repository root run `sh tests/refine43/features/run.sh`. The
synthetic model intentionally collides State hashes. A Python oracle checks
160 randomized panels plus three 64 × 64 extremes, including 4,096 distinct
new destinations. All 163 passed. Only the test harness uses Python.
