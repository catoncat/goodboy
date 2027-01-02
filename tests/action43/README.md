# From rules to an executable plan

Start with the [ferry rules](../../examples/action_ferry.boy). The author specifies two tides, four actions, the replies the operator can observe, and a delivery goal. The planner decides when to read the sign and which way to go. Run these commands from the repository root.

```sh
make -s -j1 kit
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -rf "$d"' EXIT
  build/goodboy plan "$d/route.boy" examples/action_ferry.boy -- 9
  cat "$d/route.boy"
  build/goodboy release "$d/route" "$d/route.boy"
  printf 'rising\n' | "$d/route"
  printf 'falling\n' | "$d/route"
)
```

| Deadline | Result | Reason |
|---|---|---|
| 10 minutes | [Go straight to the collection point](outputs/ferry-10.boy) | Delivery takes ten minutes regardless of the tide. |
| 9 minutes | [Choose a pier based on the reply](outputs/ferry-9.boy) | Reading the sign takes one minute. The east pier takes six minutes, the west pier eight. |
| 8 minutes | Exit 3, no file | At low tide, reading the sign and going west costs at least nine minutes. Picking a direction without looking cannot guarantee delivery under both tides. |

The output is a standalone Goodboy program. It tells the host which actions to perform and which replies to supply. An unexpected reply or end of input while waiting for one produces exit 2. The host performs the physical actions. The guarantee covers all initial conditions in the model. Unmodeled changes during execution fall outside it.

[Instrument repair](../../examples/action_repair.boy) uses the first 17 readings from instrument 5. The author assumes that at most four switches affect the output and provides a way to construct compatible tables. Each of two compatible masks has one missing entry with four possible values, giving eight complete hypotheses. The low bit is stuck at 1 and one more switch may be toggled. With equal old and new outputs as the sole goal, the planner found [setting 59](outputs/repair.boy) without seeing the actual reading at the original setting, 50. The example reports an error if a different dataset violates the one-missing-entry assumption. This is a development case.

## How the planner decides

The [front end](../../compiler/action_shape.h) derives equality and indexing from `State` and restricts the data shared across branches. A hash match still requires comparing every field. The [solver](../../compiler/action.boy) is itself a Goodboy program. The toolchain compiles it together with the author's rules, then runs the temporary executable to produce source containing only actions, input branches, and exits. The normal front end checks that source before delivery. Generating and running ordinary plans requires neither Python nor an online model.

Each node represents concrete states consistent with the same observation history, together with their remaining time. If a state appears with different amounts of time, the planner keeps the smaller one. Future transitions depend only on the state and action, so any continuation that works under the tighter deadline also works under the looser one. Every action costs positive time. The maximum time remaining decreases strictly at every child.

The planner may stop once every possible state meets the goal. Otherwise an action must be legal and affordable in every state. Only visible replies can split a node. A single failed branch rules out the action. For each viable action, the planner takes the worst remaining query count across branches and adds the cost of the current query. It minimizes that value over actions. Induction on remaining time gives the minimum worst-case query count within the model. Ties go to the lower action number. Average time and action count are outside the objective. Exhausting search capacity produces an unknown result.

## Reproduce the checks

```sh
sh tests/action43/smoke.sh
python3 -B tests/action43/check.py
```

The shell suite uses the local toolchain to test the CLI, ferry, instrument, invalid input, indistinguishable replies, hidden timing, hash collisions, quoting, multiple files, and search limits. The Python standard-library checker expands every original history separately. It tries zero queries, then one, then two, and so on, without merging states or sharing the planner's cache. The suite has 3 fixed cases with two levels of observation and 253 reproducibly generated small machines. It compiles the solver once for the shared table rules, renames generated `main` functions in batches, adds a test entry point, and builds the result locally. The running program receives no hidden starting state. The checker answers only the questions it asks.

| Cross-check of 256 development cases | Count |
|---|---:|
| Minimum worst-case observations of 0 / 1 / 2 / 3 | 106 / 49 / 8 / 3 |
| No guaranteed plan | 90 |
| Initial conditions executed across 166 feasible cases | 503 |

Disabling queries leaves 106 guaranteed completions. Preserving each observation's effects, duration, and legality while replacing all nonempty replies with one string yields 117. Branching on the real replies gives 166. Of the extra 60 cases, 11 require the action itself and 49 require distinguishing replies. Giving the planner the hidden start raises the count to 218. That privileged information would incorrectly classify 52 cases as guaranteed.

The checker also runs all initial conditions of every feasible case through the same `controller` binary. At every reply prefix, its output and exit code must match the independent policy. On all 90 infeasible cases it must exit 3 before acting. Run `python3 -B tests/action43/timing.py` to compare the two delivery modes for the print shop. These development cases still need independent evaluation by new authors. Authors must supply a finite-state model. The tool does not turn open-ended natural language into a reliable plan.
