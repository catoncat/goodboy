# All-word equivalence on delivered tables

Run `python3 -B check.py ROOT` with a repository containing `tests/invariant43/freshB` or the freshB directory itself. Compare stdout bytewise with `check.txt`. Add `--timing` for elapsed time and peak RSS on stderr. Only `cases.txt` and `pairs.txt` are inputs.

## Removing common constraints

Each required start and endpoint defines a condition. Acceptance requires all conditions. Union both undirected transition graphs. Each connected component is closed under both action sets. Factor out a component C only when all transitions and requirements, including wildcards, agree across both sides. Choose the common component with the most required starts or verify the full product if none exists.

The problems are C AND A and C AND B. Begin with the two tuples of constrained starts for A and B. Apply each action synchronously by direct lookup. Previously seen tuple pairs have identical futures under identical suffixes. Check joint acceptance at every vertex, including the root for the empty word. Exhaustion without disagreement proves A and B equivalent for all words and therefore equivalent with C restored.

The converse can fail. If C requires even length, an always-true condition and an even-length condition become indistinguishable under C. For a reduced mismatch restore C and rerun the full product with the remaining budget. Report inequality only from a full mismatch. `=` proves equivalence, `!` proves inequality and `?` means unknown. Self-tests cover masking, real differences, empty input and zero or insufficient budgets.

## Results

The original checker certified 8 pairs and left 16 unknown at 60,000 work units. Under the same joint-vertex ceiling the new check certified all 24 delivered pairs with 13,294 joint vertices and 73,422 synchronous moves. Per-pair maxima were 1,296 and 9,072. The original also charged auxiliary proofs. Work counts cannot imply time ratios. `cost.txt` includes graph scans, parsing and self-test in process measurements. Timing starts at verification entry, excluding Python startup. Peak RSS includes the interpreter. These are single local measurements.

The generator checked coordinate transformations at construction. This separate algorithm reads the emitted tables and can catch serialization drift. The two checks share authorship. No new operations were supplied to the learner. The shortcut relies on matching state IDs. Relabeled inputs can still use the full product but may exhaust the budget.
