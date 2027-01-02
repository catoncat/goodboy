# Final relearning test

On the new round-two tasks neither endpoint of a proven answer-preserving pair changed methods. A subsequent diagnostic asks what happens when different actions are removed in equal numbers.

Search for supplementary examples only among the 622 original training inputs. For each solvable task permitting at least two action deletions, hold the deadline fixed. First delete a single action. Then try adding one action back to the tightest action set. Within each layer compare the first representation against the first one changing the selected method. Stop at the first pair and solve both sides from scratch for the full answer. If one of the two selected methods wins strictly at both endpoints, add a group containing the original row and the two actual rewrites. Retrain once with the unchanged fitter and freeze.

The 64 second-round tasks never entered any fit or weight. Their scores, domains and review findings are known and cannot supply new held-out evidence.

## Training controls

Among 364 eligible old inputs, bounded search found 91 switches and produced 87 supplementary groups. Retain every original group without selecting a favorable course prefix. An equal-group-weight control repeats only the complete original groups of the selected tasks. Each group contributes its maximum, so the repeat control and supplementary groups may differ in row count. Both the new records and the repeat control produce the same first split on feature 10. The content of the rewrites cannot explain that change on its own.

## Evaluation

Three independent authors subsequently sealed `final1`, `final2` and `final3`. Report aggregate and per-family results. The primary test asks whether `new` lowers both estimated cost and checks relative to the earlier `paired` memory on unmodified new inputs. Attributing any benefit to the content of the counterexamples also requires beating `replay` on both measures.

Include fixed 21, fixed 15, the previous originals-only condition, 0 and 20. Retain per-task wins, ties and losses, individual cost components, probe costs, over-limit retries and leave-one-family-out results. Count mechanisms separately from task variants. Use the same audit program and conventions as round two.

Separately challenge the new memory on old training data with the same search scope. Record method switches and strict disadvantages as failure diagnostics only. Keep features, trees, training inputs and evaluation endpoints fixed after freezing.
