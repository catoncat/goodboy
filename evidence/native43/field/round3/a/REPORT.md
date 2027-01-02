# A3: affine envelopes in the bicycle application

Goodboy 0.4.3-dev supplied 12 observations per function in `first.boy`, checked the full domain, recompiled candidates and compared 3,249 points per function. A2 passed five, failed on bike_legs at (−1,0) and abstained after feedback. A3 passed all six on the first round, covering 19,494 input-function pairs in [−28,28]². The second application was withheld.

| Function | Attempts |
| --- | ---: |
|transfer|55457|
|dispatch|3252|
|racks|89910|
|bike_legs|85467|
|dock_moves|883|
|stock_change|70|

If length-seven search finds no explanation within ten bytes, fit extrema of several affine functions. For integer slopes from −7 to 7, use only tight supporting intercepts of magnitude ≤8. Subset dynamic programming covers the 12 observations with short expressions, rewarding multiple contacts and penalizing singleton support. Merge equivalent branch masks. Count insertions, inverse queries, joins, branch checks, slope tests and coverage transitions. The verified formula `max(-x-2y, y-x, 2x+y)` represents minimum cumulative inventory at the second stop, first stop or departure.

On 96 synthetic cases, 32 each of homogeneous envelopes, shifted envelopes and nested branches, 175 check points included overlaps. The baseline solved 25, two contacts per plane 60, one layer earlier 59, costly singletons plus branch merging 62 and added offsets 61. The 62-pass version was selected. Fresh seeds yielded 21/29/46 versus 49/46/1 correct/wrong/abstain. Nested branch passes fell from eight to seven. The compiler must reject false extrapolation. Original logs were `first*.err`, `final*.err`, `verified*.boy`, `rows4b`, `*.results` and `*.clog`.

Use a new output prefix in the original `third/` workspace. See the [common replay procedure](../../README.md) for archived evaluations.

```sh
export TMPDIR="$PWD"
nice -n 15 c++ -std=c++17 -O3 solve.cpp -o solve -lm
nice -n 15 sh derive.sh rerun replayed 1 2 3 4 5 6
nice -n 15 sh bench.sh baseline
nice -n 15 sh bench.sh compact
nice -n 15 sh confirm.sh
shasum -a 256 -c SHA256SUMS
```
