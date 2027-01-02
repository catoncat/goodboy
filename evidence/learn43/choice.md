# Selection before the final evaluation

The primary implementation is the second revision of F. On the selection set, trained F passed 105/120 with one wrong answer, versus 102/120 for empty memory. It gained three answers and lost none. The 42-byte state contains no answer replay. Adding expression-by-expression equivalence checks also passed 105 tasks in fewer attempts, but raised actual comparison and lookup overhead substantially. The primary test excludes that addition.

Use the frozen version with a limit of 16,000 attempts per task. Check the new CLI for agreement at the level of individual attempts where possible. Other frozen variants enter supplementary checks only.

Start both the primary control and earlier baselines from fresh zero state. Random-order seeds are 387, 1183 and 7879. Resampling offsets are 33737 and 80257. Explanatory controls use unrelated short random expressions and shuffled categories of course experience. Remove each nonzero evidence bucket separately and rerun. Report the additional held-out scores without retuning. See `dream-plan.md` for the separate self-generated practice experiment.
