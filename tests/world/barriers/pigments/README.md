# Can the analysis discover what must stay distinct?

Run from the repository root. Both scripts use temporary files.

```sh
make -s -j1 kit
python3 -B tests/world/barriers/pigments/check.py build/goodboy
python3 -B tests/world/barriers/pigments/scope.py build/goodboy
```

## Paired pigments

The task author recorded the prediction before reading the frozen
refinement implementation or seeing its answers. The expected outcome
was 18 impossible starts, all missed by the ordinary and two-pile
methods. Combining any two colors into one stock can spuriously enable
the mixed-pair step as soon as two beads of either color are available. The baseline is f2627c9, whose
`stdlib/barrier.boy` has SHA-256
`bae5ed129b234ff30bf41624a12eb739d706bcea5f746fd98ccb6594e1b3573d`.
The original and renamed/reversed encodings have the same 104 openings.
They test sensitivity to source order and must not be counted as independent
replications.

[check.py](check.py) explores unordered pairs until closure and checks the
result against a direct criterion. It generates the Goodboy rules separately,
runs all seven ticks with no clipped searches, and compares every outcome and
proof with that oracle. Within this family a change from equal to mixed colors
is the only way to escape the closed cycle. Giving either bead a way to
leave color zero alone makes every opening solvable.

| Analysis | Excluded out of 18 impossible | Incorrectly excluded out of 86 possible |
|---|---:|---:|
| Ordinary bounds | 0 | 0 |
| Two piles from the theater control | 0 | 0 |
| Failed-path refinement with 4,096 attempts | 18 | 0 |

The same results hold in both encodings. The six-color outputs keep six
groups, using 1,827–1,890 projected steps in one order and 944 in the other.
The query can find a sufficiently fine distinction. These results do not
show it learned the concise invariant "the two colors are equal". A single
bit recording equality would suffice to establish impossibility here.

## Which addresses matter?

[scope.py](scope.py) reuses the original theater. The first row starts with
two people in the wings. Walking stays on the same side and the lift moves
both people together. No reachable state can have one in the wings and one
at the front. Independent empty rows and a never-used edge table preserve
this argument. Five observed ticks check the execution trace.

| World | Addresses | Result at f2627c9 | Projected attempts |
|---|---:|---|---:|
| One row | 5 | closed | 84 |
| Six rows | 30 | closed | 568 |
| Same six rows plus unused edges | 66 | unknown | 0 |
| Twelve rows | 60 | closed | 1,132 |
| Thirteen rows | 65 | unknown | 0 |
| Forty rows | 200 | unknown | 0 |

The zero-attempt answers reflect the prior 64-address guard. With backward selection the padded, thirteen-row and forty-row
cases all close in 84 projected attempts after 126, 273 and 840
preliminary visits respectively.
A reverse control adds a neighbor's permit. With no permit, the reasoning
above still applies. With a permit in row 1, nothing changes on days 1–2.
On day 3 one person crosses alone and on day 4 the photograph is taken.
The harness verifies every tick and rejects a false impossibility claim.
Both versions have 72 addresses. The first now closes after 162 visits
and 84 attempts. The second stays open after 162 visits and 48 attempts.

Two opening queries in the 3,560-address Delta program show the
remaining limit. The ordinary analysis settles the first skill question.
For row 1, backward selection stops after 3,055 visits and zero projected
attempts. The connected economy exceeds the local budget. This observation
covers two queries only. The additional scans are real work, and these
counts do not measure elapsed time.
