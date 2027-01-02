# Transferring search restrictions

The [solver](search.boy) applies a word of button presses to every possible start in a finite system. It must return the first shortest word in button order that meets every specified goal. The [learner](experience.boy) records collisions between words, with no task labels or reference solutions. Before it can prune a word in another system it must verify the corresponding equality there.

## Input

The executable takes a numeric mode as its only argument. After any mode-specific header, each line describes a system in decimal integers separated by spaces. Blank lines are invalid.

1. `n` symbols (2–64) and `m` buttons (2–12).
2. `m × n` successors in button-major order. The successor for button `a` and symbol `x` is at `step[a*n+x]`.
3. `n` targets. Target `n` leaves that start unconstrained.

| Mode | Behavior | Header lines |
| ---: | --- | --- |
| 0 | Breadth-first search from scratch | None |
| 1 | Collect equations during search | None |
| 2 | Use transferred equations | Equation list |
| 3 | Use collisions from the current search | None |
| 4 | Combine transferred and current collisions | Equation list |
| 5 | Fit a retry schedule | None |
| 6 | Apply the schedule in the original order | Schedule |
| 7 | Move the first failing row to the front after a retry | Schedule |
| 8 | Use that feedback and transferred equations | Schedule, then equation list |

An equation list is a count of up to 32 followed by that many numeric codes on one line. A schedule is a decimal integer in 0..511. Bits 0–7 request prefixes of lengths 1–8. Bit 8 starts with distinct target outputs. Modes 1 and 5 emit training results instead of individual answers.

## Results

Each answer starts with a word over `a` through `l`, `_` for the empty solution, `-` for exhaustive failure or `?` for a capacity limit. Search stops at depth 16 or 60,000 distinct images including the identity. Reaching the state limit only counts as exhaustion after checking the last image for success. An open frontier at the depth limit gives no proof of impossibility.

Six counters follow the word. The first four count candidate button extensions including skipped pairs, skipped extensions, table cells read to construct images, and transitions inspected by proofs or prechecks. The last two count accepted and rejected bindings in modes 0–4, or partial searches and failed partial searches in modes 6–8. Measurements include all restarts and verification work.

## Internal encoding

`solve(w: World, b: Book, mode: u32) -> str` updates the search counters in `b.stats`. The training callback `learn(b: Book, old: u32, path: u32, a: u32)` receives a prior word, a parent word and a zero-based candidate button. Words use base 13, with zero for the empty word and digits 1–12 for buttons. The learner records the first four levels. `avoid` checks the preceding suffix of up to three buttons, represented modulo 2,197.

The [study](../../evidence/experience43/README.md) reports work per problem and the effect of the search budget separately.
