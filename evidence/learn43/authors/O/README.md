# Independent bank O

With Python 3, import `from bank import problems` in this directory. `problems(split, seed)` returns a new ordered list of category and single-character prefix program pairs. Split is 1 or 2 and seed is an integer from 0 to 4294967295. Each split has 88 tasks. A local random generator shuffles the last 87 only. Record the Python version, split, seed and digest.

## Design and screening

Two fixed sets of hand-written expressions vary nesting, symmetry and variable use. A preselected first problem anchors each split. Difficulty estimates use operation count and structure. Candidates with concentrated outputs or too little variation were revised after grid screening. The bank has no external dependencies or runtime generator. The evaluator retains the bank, categories and validation code.

An independent prefix evaluator checks every intermediate node at all 3249 points of [−28,28]². On [−4,4]² every problem needs at least 7 distinct outputs, at most 32/81 cells per value, and at least 4 distinct rows and columns. Both splits exclude duplicates under identity, argument exchange, sign reversal and combinations. A difference on the subgrid implies a difference on the full grid.

A shared panel of 12 coordinates in the verifier distinguishes all tasks in this bank. This does not guarantee uniqueness on other samples or against external programs. The evaluator checks overlap with the previously unseen course.

## Replay

Run here for aggregate results. The manifest covers only the bank source.

```sh
nice -n 15 shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B verify.py
```
