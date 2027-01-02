# Testing a search policy against its own counterexamples

This Goodboy 0.4.3-dev experiment takes a complete, deterministic state transition table. Each button maps every state to its successor. Several starting states have required destinations. A solution is a single sequence of buttons that takes **every** constrained start to its destination. The solver returns the shortest solution, breaking ties in alphabetical button order.

The learner decides which constraint to check first, how to represent the states and when to fall back to a simpler method. It never receives a task name. To challenge a policy it can change the representation or add a requirement implied by the original problem, then measure how much work the policy does on the new input.

## Run a course

Run these commands in the repository root with the Goodboy toolchain, a shell, `awk`, `sort` and `sed`. Training, rewriting, rebuilding and solving all run locally without Python or a model service.

```sh
make -s -j1 kit
work=$(mktemp -d)
lab=tools/invariant43/lab.sh
sh "$lab" learn "$work/book" < tests/experience43/course.txt
sh "$lab" solve "$work/book" keep 50000 < tests/invariant43/finalC/cases.txt
sh "$lab" challenge "$work/book" keep < tests/invariant43/finalC/cases.txt > "$work/variants.txt"
sh "$lab" solve "$work/book" keep 50000 < "$work/variants.txt"
```

Use a new directory for the learned rules. The course must contain 16 to 128 exercises, one per line, including a newline after the final exercise. The minimum leaves at least eight examples on each side of a candidate split. Training takes no answer file.

## Encode a problem

Put these space-separated integers on a single line, in order.

| Field | Meaning |
|---|---|
| `n` | Number of states, from 2 to 64 |
| `m` | Number of buttons, from 2 to 12 |
| `m × n` successors | One row of `n` states per button, flattened in button order |
| `n` destinations | One target per starting state. Use `n` for an unconstrained start. |

State numbers start at zero. In `2 2 1 0 0 0 0 0`, button `a` swaps the two states and `b` sends both to state zero. Both starts must finish at zero, so the shortest solution is `b`.

## Read the result

Each output row gives the chosen method ID, the button sequence, the number of transition-table reads, the number of attempted search expansions, the number of projection rounds and a trace of the failing starts selected for further checks. Trace IDs refer to the current representation. Map them back before comparing runs that relabel or merge states.

| Sequence | Meaning |
|---|---|
| `_` | The empty sequence satisfies the requirements. |
| `-` | Exhaustive search proved that no solution exists. |
| `?` | The search reached its 16-step bound, the capacity of a projection or the read budget. The result is unknown. |

The default budget is 50,000 reads per problem. The supported range is 16,384 to 100,000,000. A read counts one transition-table cell. For elapsed-time comparisons, also measure parsing, grouping, sorting and process startup.

## Choose a policy

| Name | Selection rule |
|---|---|
| `plain` | Choose the fixed method with the lowest total cost on the original course. |
| `first` | Prioritize stability in the first round, then compare costs. |
| `second` | Generate challenges for the first learned rule and measure the actual savings from changing methods. |
| `keep` | Start with the original course, structural rewrites and relabelings. Run up to eight further rounds against the current rule and retain the worst net savings seen for each branch and method. |
| `forget` | Use the same starting evidence. After each challenge round, retain only the latest feedback. |

The output directory contains reusable rules, logs and local binaries. It contains no answers for subsequent problems. Rebuild from the same source version when moving to another machine. Start with a small course. Training solves each exercise many times and can cost far more than a single query. If every candidate runs out of budget, the learner gets little information about which method to prefer.

## Implementation and guarantees

- [wire.boy](wire.boy) synthesizes and checks a wiring transformation on two-state machines. Extending it to larger machines requires a repeated local bijection. Each instance gets a separate check of its transitions and targets.
- [edit.boy](edit.boy) groups states by whether a future sequence can distinguish them. It can redirect transitions within the permitted classes or construct a smaller search graph by merging states. Copies acquire no new target obligations. The experiments use partial refinement only to find counterexamples.
- [order.boy](order.boy) ranks starting states that fail the current candidate. The projection queue comes from the frozen [queue.boy](../experience43/questions/queue.boy). A projection enforces a subset of the requirements. If that subset is impossible, the full problem is impossible. If the lexicographically first shortest solution to the subset passes every remaining check, no full solution can beat it.
- [gate.boy](gate.boy) and [learn.boy](learn.boy) enumerate fixed methods and conditional choices. A method ID is `289 × merge + 17 × first + second`, where `merge` is zero or one. Each key is zero for unused, or 1 through 16 in pairs, odd for descending order and even for ascending order. The eight features are target frequency, target in-degree, distinct successors, self-loops, shortest distance to the target in isolation, number of possible first buttons on shortest paths, a bitmap of those buttons and a mixed value of the reachable first-button sets across depths. Distance search stops at depth 16. The mixed value ranks candidates only. A collision carries no weight in a proof. A method cannot select the same feature twice, leaving 241 syntactic orderings per representation.
- [forge.boy](rebuild/forge.boy) synthesizes a small auxiliary machine and follows it together with an existing requirement. It adds an implied requirement only after visiting every reachable pair and finding a unique forced destination. If the check runs out of resources, it drops the proposal.
- [profit.boy](rebuild/profit.boy) measures the cost of switching methods and keeping the previous choice on the same input. It evaluates four ablations in one pass.
- [circle.boy](session/circle.boy) challenges the current formula, compares the methods learned in earlier stages and rewrites the selection rule. It stops when a rule repeats or the round budget runs out.

See the [experiment report](../../evidence/invariant43/README.md) for the complete demonstration, results and offline reproduction instructions.
