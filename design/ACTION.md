# Generating an action program from rules

Run these commands from the repository root. Choose output paths that do not exist yet.

There are two ways to deliver a plan. If the rules and public parameters are fixed, `plan` generates standalone source for that particular problem. The resulting program runs without the search engine.

```sh
make -s -j1 kit
d=$(mktemp -d)
build/goodboy plan "$d/go.boy" examples/action_ferry.boy -- 9
build/goodboy release "$d/go" "$d/go.boy"
printf 'rising\n' | "$d/go"
printf 'falling\n' | "$d/go"
```

If the deadline or history changes from day to day, `controller` compiles the rules and solver into one executable. At startup it reads the current public parameters and computes a policy that covers every possible reply. It then follows the branch for each reply it actually receives. All three runs below use the same binary.

```sh
build/goodboy controller "$d/ferry" examples/action_ferry.boy
"$d/ferry" 10
printf 'falling\n' | "$d/ferry" 9
"$d/ferry" 8 || test "$?" -eq 3
```

Both products run without a compiler or an online model. A controller retains the problem model and search data and pays the cost of searching at each startup. Changes to the rules still require recompilation. The [print shop example](../examples/printshop.boy) combines corrections to input records and planning in one program.

## Defining a problem

Supply the following record and five functions in one or more ordinary `.boy` files. Omit `main`. Pass public parameters after `--` to `plan`, or directly to the compiled controller. Both interfaces expose them through `arg` and `argc`. The generated program never receives the hidden scenario ID.

```text
struct State { ... }
fn problem() -> Problem
fn initial(i: u32) -> State
fn goal(s: State) -> bool
fn label(a: u32) -> str
fn step(s: State, a: u32) -> Move
```

- Define `State` as a flat record containing only `u32`, `int`, `bool` and `str` fields. Include every fact that can affect future behavior, even facts the controller has yet to observe. You may write ordinary helper functions. Rules must be pure and deterministic and must terminate. They cannot read or write files or standard streams, call `main` or use the reserved prefix `ap_`.
- Return `Problem(scenarios, actions, deadline)`. The three arguments are `u32` values in the ranges 1..64, 1..64 and 0..64, respectively. Number scenarios and actions from zero. `initial` constructs each possible starting state. The policy must reach `goal` in every scenario by the deadline, including the final tick. It can stop once the goal holds in all scenarios still possible.
- Give each action a distinct, nonempty, single-line name with `label`. Define the effect of one action with `step`. Return `blocked(s)` for a disabled action, `act(next_state, elapsed)` for a silent transition or `observe(next_state, elapsed, reply)` for a transition with a nonempty observation. Elapsed time must be a positive `u32`. Both replies and labels must be 1..160 bytes long and contain no ASCII control characters. The toolchain supplies these constructors.
- The chosen action must be legal and finish on time in every remaining scenario. Either all scenarios produce an observation or all remain silent. Only replies from `observe` can distinguish scenarios. To make elapsed time visible, encode it in a reply. Describe any waiting, refusals or failures in the rules. The solver minimizes the worst-case number of observations over the whole plan. Ties favor the lowest action ID.
- On success, `plan` writes ordinary `.boy` source and exits with status 0. A proof that no policy guarantees success gives status 3. Exhausted search capacity gives status 4. Neither failure writes an output file. Other errors indicate problems with the rules, tools or input. At execution time the program prints one `do name` or `ask name` per line. Only `ask` reads a reply line from standard input. A successful run ends with `done`. Missing or unrecognized replies give status 2. The caller performs the actual external actions.

## Scope and limits

The initial scenarios form a closed, exhaustive list. Given a fixed sequence of actions, each starting scenario leads to a single state. Any randomness must be representable in the finite set of starting scenarios. The guarantee excludes changes outside the model.

Every action must take positive time. Use `blocked` for an unavailable action. An observation counts even if every scenario produces the same reply. An action is unavailable if some possible states produce an observation and others remain silent. The `goal` predicate specifies when to stop. A state that already satisfies it can still take an action alongside other states that have yet to reach it. To enforce an invariant throughout the run, have `step` reject actions that would break it.

The solver supports up to 4,096 distinct concrete states, 16,384 distinct sets of possible states and 2,000,000 cumulative scenario checks for candidate actions. Each attempted action consumes as many checks as there are scenarios in the current set. If further search would exceed a limit, status 4 means the result is unknown.

For a given question, `plan` merges replies that lead to the same set of successor states and time limits. If the expanded source still exceeds the 1 MiB single-file limit, it exits with status 4. Controllers run the decision graph directly and avoid source expansion. Use trusted source programs only. As with other Goodboy commands, these quotas do not bound infinite loops or excessive allocations inside user code.

The front end conservatively restricts identifiers in rules. In addition to the prefix `ap_`, `main` and `job`, the I/O names `print`, `write`, `read_line`, `eof`, `temp_file`, `file_write`, `file_rewind`, `file_read_line`, `file_eof` and `file_close` are unavailable even as field or variable names. Ordinary identifiers such as `file_count` are fine. See the [tests and derivation](../tests/action43/README.md).
