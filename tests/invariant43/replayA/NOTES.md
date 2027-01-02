# Additional check A · Deferred writes in a print driver

A print shop needs to replace selected ink indices in an old file with designated new indices. Each command affects the entire image through a palette rotation, ink swap or color scheme. Some devices also allow merging one index into another. A separate command commits the changes. Before printing, every ink in use must meet its target and no operation may remain pending. Each target refers to one initial ink. Other states are unconstrained in the numeric table. The two drivers share command order but independently rename internal states.

The immediate driver changes the index immediately and records whether a commit is due. The deferred driver keeps the latest command in a one-slot queue. Each call executes the previous pending command. A commit also executes the old command and then clears the queue. Both deterministic machines start committed and allow arbitrarily many commits within a sequence.

## Proof for every command word

Write T(a) for the function of command a on ink indices. Before the generator shuffles commands, 0 denotes the commit button, which acts as the identity on ink. An immediate state is (color, pending flag). A deferred state is (color, pending command p), where p = 0 means no pending command. Define P(c,p) = (T(p)(c), p ≠ 0).

After command a, the deferred state is (T(p)(c), a). Its projection is (T(a)(T(p)(c)), a ≠ 0). Applying a directly to the immediate state P(c,p) yields exactly that pair. Thus the same projection relates every start after any common word, including the empty word. Each required immediate endpoint (target color, false) has a unique preimage (target color, 0). Each constrained start therefore agrees on acceptance, as does their conjunction. The drivers accept identical words and have the same lexicographically first shortest solution.

The script checks the commuting projection for every encoded state and command, the initial conditions and the unique preimage of each target. The task design supplies this proof. The result establishes no independent discovery of the projection by the tested program.

## Sampling and generation

Positive cases use 7 to 12 inks and 3 to 5 color commands plus commit. The deferred driver has at most 48 states. Targets arise from committing after 7 to 11 random color operations. Negative cases use 5 or 6 inks with reversible color transformations only and require two distinct inputs to reach a single color. This contradicts reversibility.

Candidates are considered in increasing seed order for each group. Ordinary breadth-first traversal counts mappings over the entire state space, including the initial and matching mappings. Keep the first 20 positives of shortest length at least 6 with at least 490 distinct mappings discovered by the immediate driver's first match and at most 25,000 mappings on each side. Keep the first four negative pairs whose two traversals exhaust within 16 levels with 100 to 26,000 mappings each. Insert one negative after every five positives. Fixed generation indices allow reconstruction using only the Python standard library. Set `JUDGE` to the repository's `tests/experience43/judge.py`.

```sh
python3 -B make.py
python3 -B "$JUDGE" cases.txt | cmp - answers.txt
python3 -B "$JUDGE" pairs.txt | cmp - answers.txt
```

The generator also traverses tuples of all designated starts to verify the exact answers for both representations. The files contain the immediate version, deferred version and reference answers in matching rows. Every pair comes from one device family. The internal author had worked on earlier task sets and boundary tests. Generation for this check used the interface and operation semantics without access to the current learner, other task data or measured scores.
