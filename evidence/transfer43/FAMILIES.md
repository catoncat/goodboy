# Which practice family changed task 101?

Twenty stage tasks alone reproduced the full course on the first relay test. Both used 489 attempts and 1,575 reads for the shortest program `cbcdf`. Empty memory used 1,586 attempts and 5,919 reads for the same result.

Each of the 32 subsets keeps the original order within five families of 20 tasks. Train from scratch and pass one ordering code to a fresh process for 58 tests. Task 101 always denotes the first original relay, even with shorter training.

| Families | Training reads | Orders | Task 101 reads | Passed at 50k | Gains / losses | Batch reads at 2M |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Empty | 0 | 0 / 0 | 5,919 | 47 | 0 / 0 | 1,426,433 |
| Stage | 1,707,776 | 68 / 0 | 1,575 | 51 | 4 / 0 | 1,396,586 |
| Production | 5,407,017 | 0 / 44 | 5,919 | 49 | 2 / 0 | 1,325,039 |
| Stage and production | 7,114,793 | 68 / 44 | 1,575 | 53 | 6 / 0 | 1,295,192 |
| Except stage | 17,837,542 | 66 / 68 | 4,016 | 50 | 4 / 1 | 1,436,738 |
| Except reservoirs | 12,537,797 | 68 / 44 | 1,575 | 53 | 6 / 0 | 1,295,192 |
| All | 19,545,318 | 68 / 68 | 1,575 | 51 | 4 / 0 | 1,412,310 |

The supplied grouping separates uniform and nonuniform target frequencies, in that order. Stage and relay actions are permutations preserving distinct targets for subsets of starts. All 20 stage tasks affect the uniform group. Every one of the 16 subsets containing stage chose 68 there and took 1,575 reads on task 101. No remaining subset chose 68 and the minimum was 3,928 reads. Adding all stage tasks improved the tight score by one to five. A smaller sample or another course may have the same effect. Shift calendars alone added two solves but raised first-task reads to 7,717.

All 20 production tasks affect the other group. Alone they select 44 and add event listeners D22 and D24. Combining stage and production preserves both gains. Adding reservoirs to shifts, stage, signs and production switches the second group to 68 and loses both listeners. Reservoirs also helped eight other subsets.

Memory 5576 occurs only in the two subsets containing all first four families. Omitting production leaves it unchanged. Omitting stage still gains three tasks overall. Reproducing a code, a first-task cost and an aggregate gain are distinct objectives.

## Scope and replay

The post hoc best 53/58 cannot replace the frozen 51/58. Adding a family adds 20 tasks with varying costs. At two million reads every subset passed 58 including infeasibility proofs. Reads do not measure CPU time.

After `make -s -j1 kit`, run from the project root. For an older offline kit, point the script path to its location and keep the built root as the first script argument.

```sh
python3 -B tests/transfer43/families.py . /tmp/family-check
```

The script checks frozen files, course, tests and answer digests, compiles the learner once and reruns an independent judge. It checks all 3,712 outcomes against budget and answers. A `?` means unknown. Repeated evaluations do not increase sample size. In the [raw table](families.csv), A–E mean shifts, two reservoirs, stage, signs and production. C and D in `gained` and `lost` identify exam groups.
