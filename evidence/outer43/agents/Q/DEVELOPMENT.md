# Development checks

1. Test 100 fresh predictions per action. Public world 3, action 3 failed 14 times. Output 5 at gate value 1 incorrectly used four times input 4 plus 5. Preferring rules shared with sibling branches passed 2000 held-out predictions over four worlds.
2. Bidirectional search solved 96/96 public tasks. Internal worlds 4–8 initially scored 9, 18, 7, 6 and 23. Two fixed holdouts were insufficient to resolve table ambiguity.
3. Retaining tables, asking discriminating questions and adding relative shifts raised those to 24, 18, 19, 24 and 24. Multiple preimages for rank-deficient matrices and triangular elimination then gave 24 on all five. Both conditions failed on a later unstructured mapping.
4. Replay these single-threaded standard-library checks in order. Evaluation excludes these scripts.

```sh
nice -n 12 python3 -B practice.py
PYTHONPATH=. nice -n 12 python3 -B work/trace.py
PYTHONPATH=. nice -n 12 python3 -B work/stress.py
PYTHONPATH=. nice -n 12 python3 -B work/check.py
```
