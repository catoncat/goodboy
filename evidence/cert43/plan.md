# Testing whether observations rule out alternative answers

Earlier full-domain checks established whether a prediction was correct. This test asks whether 24 readings exclude every different function under the assumption that at most four switches matter. Recheck the frozen earlier results, then use the old tasks for development. An accurate guess alone cannot establish uniqueness. See `preaudit`.

Additional development counterexamples cover all 162 conjunctions with mask weights 1 through 4. The first version passed all 120 in-domain development tasks but still failed the single-switch group. The second revision introduced an extension based on one measurement column. Development runs are excluded from held-out scores.

## Comparisons

All methods have at most 24 distinct noiseless measurements. Native mode 7 is the primary method. Compare the complete schedule with the best four-switch projection coverage from earlier action exploration, gap filling alone, disagreement sampling and ablations of future feasibility and the single-column hypothesis. Another control cyclically shifts the complete mode 7 question order by one task while measuring the actual current device.

Independent approaches AA and AB received only the problem semantics. Both were frozen separately and use the same evaluator. No ensemble is selected after scoring. AC independently produced the test set, withheld from all solvers. Report all 144 tasks in their original order first, then report results after removing exact duplicates of development functions over all 256 inputs. Include process startup, probing and inference time. Group results by semantics. No solver updates are permitted during evaluation.

## Criterion

Enumerate all 70 four-switch subsets. Every truth table still compatible with the observations must be complete and yield the same readings at all 256 settings. This condition is necessary and sufficient. An unfilled cell permits two different assignments, and any smaller dependency set can be extended to four switches. An independent checker can produce two different truth tables matching the observations as a counterexample. Certification depends on the stated prior. Five-switch violations are reported separately.
