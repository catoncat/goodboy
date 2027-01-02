# What must the analysis count?

```sh
make -s -j1 kit
python3 -B tests/world/barriers/transfer/check.py build/goodboy
python3 -B tests/world/barriers/transfer/witness.py build/goodboy
python3 -B tests/world/barriers/refine/check.py build/goodboy
python3 -B tests/world/barriers/challenge/oracle.py build/goodboy --refine
```

## Three ways to rule out an exchange

The [checker](check.py) constructs each legal state graph from independent stock changes. It also checks every balance after each of five native ticks. The graph determines impossibility. A failure to finish in five ticks would be insufficient.

| Program | Starts | Impossible | Price and interval proofs | Two-pile control alone | After refinement | Reached |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Workshop](workshop.boy) | 41 | 11 | 11 | 0 | 11 | 30 |
| [Theater](theater.boy) | 30 | 6 | 0 | 6 | 6 | 24 |
| Theater with solo rides | 10 | 0 | 0 | 0 | 0 | 10 |
| [Batches](batches.boy) | 20 | 14 | 0 | 14 | 14 | 6 |

All three analyses leave all 70 reachable controls open. The workshop can exchange one sheet for three pieces or one buckle for two pieces in either direction. A kit needs a sheet and a buckle. The cases cover every inventory worth at most eight pieces. Unit prices at 8bfd202 proved two of the eleven exclusions. Repricing at 031adf2 proved all eleven.

In the theater only pairs can ride the lift. A picture needs one person on each side. The [two-pile control](project.boy) tries every partition in order of increasing subset size up to nine columns. It requires pre-goal exchanges to conserve total count. The first useful subset is wings plus lift. In the batch plant, the first useful subset is raw plus rinsed. A batch of three can be treated and two can be returned. Starting with three untreated items, the treated count can be 0, 3 or 1 but never 2. A common step divisor alone cannot establish this.

These cases were available during development of `refine_zero`. It replays infeasible paths to select individual addresses, then verifies possible mergers. It finds two groups after two or three splits in all 20 new proofs. Either group may be numbered first. The two-pile control reaches the same conclusions on these examples. No speed comparison follows from these counts.

## Recognizing a limit of price proofs

The [diagnostic](witness.boy) and [independent replay](witness.py) run separately on the 91 original openings without the solo variant. The programs use timeless, unguarded, single-row exchanges. This diagnostic executes the generated step function on private turns, independent of search ranking.

* From two people at the lift, two returns put both in the wings. Riding up and walking twice puts both at the front. The midpoint of these two reachable states has one at each end and enables the picture. Every convex set containing the endpoints contains that midpoint. No conjunction of affine inequalities on those counts can separate all reachable states from the enabled input.
* For six other openings, a path from twice the opening stock reaches twice a state enabling shipment. Any linear price nonincreasing on every exchange must value that enabling state at or below the opening. This weaker obstruction leaves room for bounds valid only inside an inductive region.

The diagnostic first accepts 11 ordinary proofs. Of the remaining 80 openings, 59 show a path to the target, 15 have a midpoint and six have a doubled witness. The last two outcomes trigger the two-pile control. It finds 20 proofs. One three-person theater opening has a midpoint **and** a legal path. Treating the midpoint itself as a proof of impossibility would give a false answer. The diagnostic caps search at 256 states per scale and assumes the small fixture counts.

## Independent transfer and limits

The [five-jaw chuck](../refine/chuck.boy) and its [reference graph](../refine/check.py) were written independently of the refinement algorithm. The author predicted 17 states and 41 legal applications, with only the bridge fixture reachable. The analyzer used for the first test had source digest `bae5ed129b234ff30bf41624a12eb739d706bcea5f746fd98ccb6594e1b3573d` for `stdlib/barrier.boy`.

Every cam moves two neighboring jaws together. The ordinary bounds leave both locks open. Starting with all cells in one group also admits both. The first two projected attempts to lock solo need A up and B down respectively. Five failed paths ultimately isolate A up, B down, E down, C up and D up. The final query puts those five in one group. Its possible counts are 0, 2 and 4. Locking solo needs three of them. The other lock remains possible. The judge independently reconstructs all four projected states, including the terminal one. Total search cost is 2,954 projected step attempts with a budget of 4,096. At one attempt the query returns an inconclusive result.

The [belt](../challenge/belt.boy) uses two rows, directed edges and quantity-changing steps. Refinement increases proven permanent zeros from 72 to 75 of 81. Six remain open. Other regressions cover a group total above the unsigned 32-bit range, a guard sharing its input with a take, and a payment that changes the recipient without changing total cash.


The [paired pigments challenge](../pigments/README.md) tests a separate
family recorded after the refinement implementation was frozen.

## Does an unrelated table change the answer?

Adding an unused edge table to a six-row theater increases the number of
logical cells from 30 to 66. At f2627c9 this exceeded the 64-cell search
limit before any projected exchange was tried.

[Company](../refine/company.boy) uses 40 stages and two edge tables for
3,440 logical cells. Each stage starts with two actors. The query about
stage zero visits 1,080 rule instances to determine the relevant addresses.
It keeps five, checks 84 projected exchanges and proves exclusion.

Give the last stage one sheet of paper. It can issue a permit to stage
zero only on or after tick three. The same query now retains seven
addresses including the paper and the directed permit. It leaves the
outcome open after 1,320 visits and 215 projected exchanges. On tick
three the permit arrives, on tick four one actor crosses alone and on
tick five the picture is taken. The test checks both executions.
