# Uniform control over order pairs

For each of two groups in the original 58 tasks, independently choose one of the 57 permitted ordering codes with equal weight. Hold each pair fixed for all tasks. The 3,249 pairs include cold and trained codes. Different codes may behave identically.

At 50,000 reads, cold memory solved 47 cases, the uniform mean was 49.12 and learned code 5576 solved 51. Of all pairs, 411 did better, 110 tied and 2,728 did worse. **16.04%** matched or exceeded training and 358 solved more with fewer reads.

| Limit | Learned reads | Uniform median reads | Pairs using fewer / same / more |
| ---: | ---: | ---: | ---: |
| 50,000 | 795,628 | 827,901 | 628 / 1 / 2,620 |
| 2,000,000 | 1,412,310 | 1,371,040 | 1,991 / 1 / 1,257 |

Tight-budget reads include abstentions and can reward early exit. At the higher limit every pair solved 58, and **61.28% used fewer reads than the learner**. Training costs are excluded. This is a post hoc diagnosis on known tasks, with no significance claim.

Group 0 contains 16 tasks with uniform target frequencies, ignoring unspecified targets. Group 1 contains 42 others. For each budget the frozen program ran 57 shared-code settings. Independent judging replayed routes and verified infeasibility. Unresolved cases earned no credit. Add group 0 from one row of [the group table](nulls.csv) to group 1 from another at the same budget to recover each pair. Eight mixed settings per budget independently matched answers, reads and search counts.

Run from a built checkout. The script verifies frozen digests and accepts an alternate output directory.

```sh
python3 -B tests/transfer43/nulls.py . evidence/transfer43
```
