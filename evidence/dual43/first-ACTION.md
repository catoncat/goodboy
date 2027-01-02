# Goodboy action programs from rules

This is the original frozen author interface for independent validation. Run these commands from the repository root. Output paths must be new.

```sh
make -s -j1 kit
d=$(mktemp -d)
build/goodboy plan "$d/go.boy" examples/action_ferry.boy -- 9
build/goodboy release "$d/go" "$d/go.boy"
printf 'rising\n' | "$d/go"
printf 'falling\n' | "$d/go"
```

Each problem supplies the following record and five functions in one or more ordinary `.boy` files. No `main` is needed. Arguments after `--` are available through `arg` and `argc` at planning time. The generated program receives no hidden scenario identifier.

```text
struct State { ... }
fn problem() -> Problem
fn initial(i: u32) -> State
fn goal(s: State) -> bool
fn label(a: u32) -> str
fn step(s: State, a: u32) -> Move
```

- `State` is a user-defined flat record containing only `u32`, `int`, `bool` and `str`. Include every fact affecting future behavior, even unobserved ones. Ordinary helper functions are allowed. Rules must be deterministic, pure and terminating. They cannot read or write files, use standard I/O, call `main` or use the reserved `ap_` prefix.
- Return `Problem(scenarios, actions, deadline)`. The three `u32` arguments have ranges 1..64, 1..64 and 0..64 respectively. Indices start at zero. `initial` generates each possible starting state. All scenarios must reach `goal` by the deadline, including exactly at the deadline. The plan may stop when the goal is met. Success requires every remaining possible scenario to have reached the goal.
- `label` returns a distinct, nonempty single-line name for each action. `step` describes just one action. Return `blocked(s)` to disable it, `act(next, elapsed)` to act without observation or `observe(next, elapsed, reply)` to receive a nonempty observation. Elapsed time is a positive `u32`. Names and replies must be 1..160 bytes with no ASCII control characters. The toolchain supplies the constructors.
- An action must be legal and within time for every current scenario. All outcomes must observe, or all must be silent. Only the `observe` reply can distinguish scenarios. Time is implicit and unavailable to the caller unless explicitly encoded in the reply. Model waits, refusals and failures in the rules. The objective minimizes the worst-case count of observations over the full path. Ties favor the lower action index.
- Successful generation writes ordinary `.boy` source and exits 0. Exit 3 means a proof that no guaranteed plan exists. Exit 4 means the search capacity was exhausted. Neither writes a program. Other errors indicate problems with the model, tools or input. The executable prints `do name` or `ask name` on separate lines. Only `ask` reads one reply from standard input. The final line is `done`. An unknown reply or missing input exits 2. The caller executes real external actions.

## Limits of this version

The initial scenarios form an exhaustive closed set. A deterministic action sequence takes each initial scenario to one state. Any randomness must be represented in the finite set of initial scenarios. The guarantee excludes undeclared changes in the real world. Each action takes positive time. Use `blocked` for unavailable actions. An observation counts even if all replies are identical. An action with both observed and silent outcomes among the candidate states is unavailable.

`goal` is a stopping condition. A scenario already satisfying the goal may still have to take actions alongside scenarios that do not. To enforce continuing invariants, `step` must reject actions that violate them.

The limits are 4,096 distinct concrete states, 16,384 distinct sets of possible states and 2,000,000 scenario evaluations across candidate actions. Each attempt costs the current set size. If processing must continue after any limit runs out, the planner exits 4. This gives no proof of infeasibility. As with other Goodboy commands, use trusted sources. These budgets cannot stop infinite loops or excessive allocations in user code.
