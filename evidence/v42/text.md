# Streaming text experiments

The isolated checkout used the 0.4.1 research bundle, with the same
`_Noreturn void fail` declaration on both sides. All three programs still
construct their input bytes. Parse creates a fresh scanner each round,
and recursive calls share only that round's cursor. JSON reads the
serialized buffer and checks each field as before.

## Decisions

- **Parse.** The old code needed to pass byte positions back through
  recursion, duplicate the decimal scanner and append an end sentinel.
  A general byte cursor exposes separate operations for a number or a
  single symbol. Its four-byte decimal probe is bounded by the length
  of the current slice. With the upstream `engine.code.bare` and
  `engine.code.tokens` functions, jobs/parse.boy went from 761 to 487
  tokens and changes/parse.boy from 832 to 558. Their edit distance
  stayed at 77. Linux [paired data](selparse.json) show 1.005× with
  6/12 wins for the cursor (`move` against `fail`). We retain it for
  smaller source and do not attribute the [separate improvement](attrs.log)
  from `_Noreturn` to the cursor. A flat signed-weight alternative
  (`selparse`) fell to 0.921× with 1/12 wins.
- **JSON.** The reader already rejects embedded zero bytes. Recording
  the end of this validated copy permits one bounded comparison for
  expected literals, including tokens containing NUL. The writer now
  appends unescaped strings with both quotes in one checked copy when
  space permits. The [Linux samples](text1.json) give median times of
  2,167.29 µs for `direct` and 1,567.08 µs for `text1`, with a median
  paired ratio of 1.375× and 9/9 wins. The [summary](text1.log) uses
  a different reference, `fail`.
- **Markdown.** Branch reordering, batching lowercase letters and
  reordering phrase production were inconsistent. Copying a span until
  a byte-set match showed a modest local gain, but only 4/7 wins for two
  variants at the alternate size. We left both the API and Markdown
  programs unchanged for this experiment.

[Local Clang screening results](text-clang.log) are exploratory. Each
row gives the program, source group, variant, input sizes, two median
CPU times in µs per request, median paired speed ratio, wins and pairs.
Each measurement ran one child with four requests. The order alternated,
one warm-up pair was discarded, and all answers were compared. The JSON
series adds bounded expect, faster quote appends, inline reader wrappers,
then the single-copy quote path (`expectquoteinlinendup`). The later
parse trials vary space handling and digit grouping. Shared-machine
noise was substantial. None of these samples is an official leaderboard
result.

## Correctness

Run from the research checkout after building the compiler.

```sh
python3 -B tests/api_text.py
python3 -B tests/text42.py
python3 -B tools/text42_check.py
python3 -B tools/text42_check.py --seed 28716427
```

The first two clients passed in build and release, including all 18
invalid cases, tokenizer comparisons at all four byte positions,
cursor aliasing, overflow, sliced input, quoted aliases, buffers across
growth boundaries and all 256 quoted byte values. The independent
upstream oracle supplied 88 original and 62 changed answers per mode
for each seed. The first seed ran normally and the second ran with
AddressSanitizer and UndefinedBehaviorSanitizer enabled on the compiler,
library and generated programs. Both clients also passed under the
sanitizers. The language manual's scanner example prints 12, + and 4
on separate lines.
