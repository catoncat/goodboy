# Inferring requirements from the transition table

These development checks use the old course and groups C and D. The solver is unchanged.

## Adding and removing constraints

C3 has 16 starts and leaves state 15 unconstrained. The table and other requirements force **every valid word to send 15 to 0**. Adding that condition preserves all solutions, including the shortest, `adbdbfa`.

D24 has 38 starts. The policy trained on 100 exercises ran out after 49,990 reads. Only 11 constraints suffice, and the same search found `abcdbdca` with 21,788 reads. The proof itself took 46,080 reads, putting the combined cost above 50,000. A post-hoc filter limited to ordered pairs sharing a target distinct from either start used 1,488 proof reads and 20,477 search reads. Applying this handcrafted filter throughout the course put 39 cases over 50,000.

Individual redundancy does not imply joint redundancy. Removing all separately redundant D24 requirements wrongly accepts `abdcdbca`. In course case 3 each of seven conditions can be removed alone, but removing all admits the empty word. Remove each deleted condition from subsequent proof premises. The deliberately unsafe control yielded witnesses on 46 of 158 tasks and exhausted verification on seven. Never train or answer on these unsafe variants.

## Procedure and guarantees

Explore every position pair reachable from (x,y) under common actions. The closure has at most n² pairs, includes the empty word and covers every possible common trajectory. Restrict x to its required target and collect corresponding y endpoints. Intersect these sets across other conditions. A singleton forces y to that endpoint.

Fill an empty target this way, or temporarily exclude a specified condition and remove it if others force it. Bidirectional implication preserves all finite words. Pair projections and intersection are incomplete. Failure to infer a target leaves redundancy open. The closure operation, logical operations, target edits and two deletion orders are supplied. The program computes actual implications without domain labels or known answers.

Goodboy performs closure, inference, generation, trial solving and relearning. A Python checker independently reconstructs pairs using sets and a work stack, recovers original conditions from retained ones and verifies additions. An empty implication set indicates inconsistent premises. All three official rewrites and the extra simplification passed on 158 cases each, including some unchanged tasks. A prior independent judge checked answers. Only the deliberately unsafe witness search uses depth 16 and roughly 20,000 distinct images.

## Learning outcome

In 100 old training cases, 50 allowed deletion, 21 addition and eight changed classification by uniformity of target frequency. Summing the frozen orderer's relative losses on originals selected `5576`. Taking worst losses within each group across original, forward deletion, reverse deletion and added constraints, then summing by task, selected `5414`. Uniform groups still prioritize difficult starts then those reaching more positions. Nonuniform groups now break ties by more edges entering the target.

Original training cost 19,545,318 reads. Relearning cost 34,706,782 closure reads plus 71,207,387 trial reads across the four forms. Deployment passes a single code without computing closures.

| Original inputs, limit 50,000 each | Original | Relearned |
|---|---:|---:|
| Reads on 100 exercises | 282,133 | 271,906 |
| C correct | 31 / 32 | 31 / 32 |
| D correct | 20 / 26 | 20 / 26 |
| C and D reads | 795,628 | 807,070 |

Training reads fell but transfer reads rose 1.44%. The original remains in use. C allowed deletion in 31/32 cases and addition in nine. D allowed deletion in 24/26 and addition in four. These are table reads only. The development cases did not select a release version.

## Reproduce

Pass the built Goodboy root or original offline workspace and a new output directory. The script extracts shared functions before main from `ask.boy`, calls `queue.boy`, runs two executables serially and removes temporary files without changing sources.

```sh
sh run.sh ROOT OUT
```

In [proofs](records/proofs.tsv), goals0 through goals4 refer to the original, forward deletion, reverse deletion, addition and unsafe control. A target equal to the number of starts is blank. In `mismatch_unsafe`, `_` means empty word, `?` unproved, `=` unchanged or closure-equivalent, and other strings are witnesses. `probe_prep` includes all extra preparation even when over budget. That control abstains on overrun and cannot support a uniform-budget claim.

[Transfer](records/results.csv) separates original and rewritten costs by group and excludes offline generation. [Training](records/memory.txt) records task count, old and new rules, original reads, new closure and trial reads and the number changing groups.
