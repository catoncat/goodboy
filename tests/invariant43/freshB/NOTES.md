# Task family B · Film registration

Each paired task describes four fine-adjustment dials and a film feed wheel. Each button advances the four dials by integer offsets with wraparound and rotates the feed wheel or swaps two of its slots. Targets specify final marks from designated starting readings and final positions for selected slots. Feed-wheel operations generally do not commute.

Marks, slots and buttons are randomly renamed. The solver sees only numeric operation tables. States outside the designated starts remain unconstrained. Within each pair, the state IDs, button order, number of states, constrained starts and feed-wheel rules stay the same.

## Equality of accepted words

The alternate task changes the gearing of the dials. Let p be the common period of the four dials, s the initial reading vector and h the required total displacement. Button a supplies displacement d(a). For a word w, the net displacement z(w) is the componentwise sum of these displacements modulo p.

The generator applies 12 random changes, each adding or subtracting component j from component i with i ≠ j. Each change has an inverse, even for a composite period. Let M be their composition. With new gearing each button applies M d(a), the target is s + M h, and the initial pointers stay fixed. The new net displacement is M z(w). The new target is met exactly when M z(w) = M h, equivalently z(w) = h. The feed wheel is identical in both tasks. This holds for the empty word and all lengths. Both tasks have the same feasible words, optimal lengths and lexicographic tie order.

Generation also enumerates all p⁴ displacement vectors and independently checks that M is bijective and commutes with every button at every position under the new gearing. In each pair at least one button has different fixed-point counts, ruling out a single common state renaming as the explanation. This is an author-supplied transfer test. Discovery of the rewrite itself is outside its scope.

## Selection, reconstruction and limits

The files `cases.txt`, `pairs.txt` and `answers.txt` contain originals, variants and answers in matching rows. Run `python3 -B make.py` to rebuild them. A standard library breadth-first traversal uses the entire tuple of constrained starts. It finds the lexicographically first shortest word for each representation or proves infeasibility by exhaustion. The shared evaluator separately checked both inputs line by line. Set `JUDGE` to `tests/experience43/judge.py` in the repository.

```sh
python3 -B "$JUDGE" cases.txt | cmp - answers.txt
python3 -B "$JUDGE" pairs.txt | cmp - answers.txt
```

Positive targets come from 6 to 10 steps. Negative targets require two different feed slots to reach the same endpoint, violating injectivity because each feed action is a permutation. In fixed seed order take the first 20 positive cases with a shortest length of 6 to 16 and 1,500 to 19,000 complete mappings discovered by the first match. Negative cases use smaller periods and fewer slots. Keep the first four that exhaust within 16 levels with closure size from 220 to 20,000. Counts include the identity and any matching mapping. Each five positives are followed by one negative. Only ordinary breadth-first search on the original controls selection. Verification and execution choices do not affect it. Both sides of each pair come from a single device family and cannot be counted as independent samples.

The internal author had prior experience with boundary tests and earlier implementations. This round used the existing public evaluator, with no access to the current frozen artifacts, learner or performance data. The test is independent of current development within the project, with no external third-party validation.
