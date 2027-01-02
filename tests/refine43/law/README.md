# Which actions can be removed without changing a plan?

Given a solved conditional action tree and a retention mask, predict whether resolving the reduced task yields the **same canonical tree**. Every branch breaks ties by lowest original action ID. Two proofs of infeasibility count as equal.

Learned program `287` traverses every silent successor and every reply branch, checking both commands and questions. It predicts equality exactly when no removed action appears in the tree.

## Search space and inputs

- The supplied language has 512 programs. Independently enable checks on silent actions and questions and traversal of silent successors, first replies and other replies. Choose one of eight predicates on an action ID (removed, retained, first or last removed, before or after the first removed, even or odd). Aggregate by any hit or no hit. No traversal or check is mandatory.
- The generator solves the original task, disables actions by mask and solves independently. Labels compare worst-case questions, canonical actions and complete continuations under all replies. Prediction sees only tree and mask and rejects rows with labels.
- [law.boy](law.boy) prefers fewer enabled instructions, then lower encoding. On a wrong prediction, find the smallest failing sample by action nodes, total actions, deletion count and input order. Eliminate all candidates making that error and choose again. Contradictory courses with no consistent program return exit 3.
- Goodboy handles training and prediction. [native.py](native.py) passes native teacher rows through unchanged. Python enumerates old tables and checks outputs. Local reply IDs are regenerated per node. Compare complete anonymous subtrees with multiplicity, silent/query type, action IDs and labels. Rows for one problem must agree even on local IDs. Anonymous checks alone can miss swapped reply names. [check.py](check.py) separately uses a Python reference planner retaining numeric replies.

## Counterexamples

The first 80 tables from the [generator](../judge.py) yielded 1,571 samples. After eight revisions only 287 of the 512 programs fit all samples. [Native](../../../evidence/refine43/law.log) and [independent](../../../evidence/refine43/independent-law.txt) records show rejected programs, sample indices and candidate counts.

- The smallest training case preserving the first action and worst query count while changing later actions was `silent-tie` with mask `1101`. Removing 2 changes actions 0,2 to 0,3. Neither plan asks anything.
- Program 271 checks commands and questions but follows only the first reply. On `random-70`, question 3 leads to action 1 on reply 1 and action 2 on reply 2. Mask `1101` removes the latter, changing a one-question guarantee to infeasibility. Following only other replies (279) then failed on `1011`. Score 65 means no guarantee.
- After freezing, all 5,511 comparisons on 240 remaining old tables agreed. Excluding originally infeasible tasks and no deletions left 2,777 real edits, with 722 unchanged and 2,055 changed. Among changes, 142 retained both the first action and worst query count. This reuses one development generator.

## Proof and limits

The following argument is separate from the learner's finite enumeration. Assume global deletion only. Preserve IDs, tasks, starts, replies and deadlines. Fewer actions cannot make an infeasible task feasible. If every action of a feasible tree remains available, every reachable node remains feasible. Restricting choices cannot lower optimal worst-case cost or add a smaller tied ID. Apply recursively to preserve the tree. Conversely, removing any used action makes the identical executable tree impossible.

This relies on reachable branches and unchanged action semantics. It covers neither added actions, renumbering, changed costs or replies, partial traces nor unknowns caused by exhaustion. It makes no speed claim and requires an original tree. Uniqueness on the finite samples is relative to the supplied grammar.

## Reproduce

Run from the root. The independent check needs Goodboy and the Python standard library. The native check additionally takes a compiled teacher. Use `--judge PATH` or `--goodboy PATH` for alternate paths. `--save NEWFILE` refuses to overwrite existing files. Both fit before freezing the program for remaining cases.

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  TEACHER="$d/teacher"
  sh tools/refine43/build.sh --exact teach "$TEACHER" tests/practice43/random.boy
  nice -n 16 python3 -B tests/refine43/law/check.py
  nice -n 16 python3 -B tests/refine43/law/native.py "$TEACHER"
)
```

Learning and prediction also run without Python. Each line contains decimal integers. Give action count and retention bits by original ID, with 1 meaning kept. Then encode the original tree in preorder. Zero ends a branch, 1 marks proven root infeasibility, and other nodes give action ID plus 2, child count and ordered reply/subtree pairs. A silent successor has ID 0. Query replies are strictly increasing positive integers. Append label 1 for unchanged or 0 for changed only to training rows. `law learn` reads stdin and prints counterexamples and `fit program_id consistent_count sample_count`. Limits are 8,192 rows, 64 actions and depth 64.

Both rows below encode silent actions 0,2. Removing 2 and removing 1 produce 0 and 1 respectively.

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  build/goodboy release "$d/law" tests/refine43/law/law.boy
  printf '%s\n' '4 1 1 0 1 2 1 0 4 1 0 0' '4 1 0 1 1 2 1 0 4 1 0 0' |
    "$d/law" predict "$(cat tools/refine43/deletion.law)"
)
```
