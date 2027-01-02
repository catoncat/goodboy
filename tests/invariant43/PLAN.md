# Evaluation protocol

Training uses the original 100 lessons. Earlier sets C and D, the earlier caves and every example seen before this evaluation are development data. Strategies are fixed before the new scores are available. `CORE.sha256` identifies the main program, learning records and evaluator. Two internal authors prepared 40 and 36 tasks respectively, with separate rewrites. Each prepared another new set after the core was frozen. The contributors shared project context, used file-level separation and had also reviewed code before preparing the later sets. This is internal evaluation with limited isolation.

## Primary comparison

Use 76 new original tasks, a budget of 50,000 transition-table reads per task, a 16-step horizon and a limit of 60,000 states per projection. The baselines are the untrained original ordering 0, priority 124 equivalent to the previous 5576, and fixed strategy 167 selected for total cost on original tasks alone.

The primary method `gate4` first minimizes changes in search counts or rounds caused by structural rewrites. It then relearns using the worst read count over three representations. Compare these alternatives.

- `gate0` uses ordinary synthesis.
- `gate1` rules out only changes in method selection.
- `gate2` uses a smaller menu.
- `gate3` rules out only selection changes, then uses worst-case cost.
- One fixed strategy gives every variation one vote.
- Another adds state merging to the fixed total-cost winner.

Rank by number of exact answers first, then total reads. Report all strategies. Also recheck both component strategies of the primary method without state merging.

## Sensitivity and scoring

Repeat with a 2,000,000-read budget. Test independent rewrites, structural rewrites produced by the same mechanism and local relabelings. Report inputs separately without counting variants as independent tasks. Include original successes, rewritten successes, paired successes, actual losses and gains, reads and same-machine time alongside selection changes. Evaluation tasks never update learned state. The original course produces identical behavior for `gate0` and `gate1`, providing a control for whether counterexamples distinguish hypotheses. Removing experience and removing automatically discovered transformations are separate interventions.

The independent evaluator first recomputes the supplied answers. An original shortest, lexicographically first word may be reused only after proving that the two representations accept the same words at every length. Otherwise recompute the shortest word and report the case separately. An exhausted proof budget provides no equivalence claim. Report every incorrect answer and directly replay positive answers from each start. `?` means the budget ran out, `-` means exhaustive search established infeasibility and `_` is the empty program. Short same-machine timings are approximate. The primitives, proof templates, synthesis grammar and objective are supplied by design. These tests establish no general claim about unbounded induction or universal discovery.
