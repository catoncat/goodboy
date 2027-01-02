# Equivalence for every action sequence

`proof.py` compares two finite deterministic transition problems without training records, search code or answers. Each space-separated row gives state count n, action count m, m × n successors in action-major order and n targets. States are zero-based. Target n leaves that start unconstrained. State counts can differ. Action order and meaning must align.

```python
from proof import prove, accepts
before = "2 2 0 1 0 1 0 2"
after  = "2 2 0 1 1 0 0 2"
word, work = prove(before, after)
assert word == "b"
assert accepts(before, word) and not accepts(after, word)
```

Both shortest programs are empty, yet action b distinguishes the two problems. Requiring identical success for **every finite sequence** preserves infeasibility and the shortest solution with lexicographic tie-breaking. A distinguishing word can disprove this stronger condition while leaving the shortest answer intact.

`prove(before, after, limit=60000)` returns a result and work count. `=` certifies equivalence, `?` means exhaustion, and any other result is the first shortest distinguishing word in action order, with `_` for empty. Count the root once, states of optional target automata, pairs for implication checks and each distinct vector of the joint search. Repeated refinement and edge operations are not charged individually. Keep this count separate from transition reads and CPU time. `accepts(line, word)` directly replays every constrained start with no length limit.

## Proof procedure

Each target gets its own copy of the transition graph with that target as its sole accepting state. A start condition defines a language. The problem accepts their intersection.

1. Partition copies from both sides by acceptance, then refine by current class and classes of all successors until the class count stops changing. States in one final class agree on acceptance and stay together under each action. Induction on remaining word length proves identical behavior. Equal sets of starting classes therefore suffice, ignoring duplicates and internal labels.
2. For different class sets, seek an implication witness for each missing condition in the opposite set. Traverse successor pairs synchronously and reject any pair where the premise accepts and the conclusion rejects. Bidirectional coverage proves equal intersections. Reuse only fully closed successful pairs. This shortcut may miss conditions implied jointly.
3. Cap shortcuts at one third of the total state budget. If they fail, use the original constraints and remaining budget. Traverse joint images of all constrained starts in length and then lexicographic order. Equal images have identical futures, so retain the first path only. The first disagreement is the shortest witness. Exhaustion of reachable states proves equivalence. Budget exhaustion yields unknown. No length-16 cutoff applies.

The checker only evaluates supplied rewrites. It ignores names, presentation, extra costs and runtime and provides no search hints.

## Small exhaustive check

Run `python3 -B test_proof.py` here. The reference keeps all columns, including unconstrained ones, without partitioning or implication checks.

- Two states and two buttons give 144 problems. All 20,736 ordered pairs matched full-vector BFS. Of these, 1,860 were equivalent, 10,240 differed on empty input and 8,636 required a nonempty witness. Cycling budgets from 0 to 7 produced no incorrect conclusive answer.
- Another 1,000 fixed-seed pairs with 2–4 states and 2–4 actions included unequal sizes, relabeling, single-edge edits and constraint removal. Counts were 567 equivalent, 117 empty witnesses and 316 nonempty. The initial five-state range exceeded the reference's 100,000-state cap in one case, so the entire group was restricted.
- One pair first differs at length 18. Another relabels 12 states with a rotation and adjacent swap. These generate all adjacent swaps and hence 12! = 479,001,600 full images. The shortcut registered 289 states for this pair. This indicates avoided enumeration only.
