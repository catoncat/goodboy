# A2: separate deduplication from lookup

Deduplication uses all 12 outputs, while inverse joins share a three-coordinate index selected by largest target magnitude. Chains retain every collision. Addition, subtraction, exact division and outer absolute value share one inverse loop over at most eight signs, followed by full verification. Ordinary and absolute extrema share coverage masks. Search starts in batches at length six and stops growing the table when a short witness appears. A 0/0 projection skips that product lookup, so valid programs can be lost. Input bounds match A1. Insertions, residual lookups, complete pair checks, extrema pairs and sign substitutions count toward attempts. Construction and collisions do not. Across 512 tasks the mean changed from about 146,270 to 107,319 with differing counting units.

Each set of 256 combines random trees with compositions of three small trees and optional outer operators. Each task has 12 examples plus 116 checks. A is development. B uses a fresh seed after freeze. Entries give passes, errors, abstentions and batch CPU seconds.

| Set | A1 | A2 |
| --- | --- | --- |
| A | 175 / 61 / 20, 0.50 | 178 / 61 / 17, 0.13 |
| B | 188 / 51 / 17, 0.46 | 187 / 52 / 17, 0.12 |

Both passed 63/64 original tasks. Mean CPU across sets fell from 1.88 to 0.49 ms/task without consistent accuracy gain. On A, three-coordinate deduplication passed 173 in 0.89 s. Full deduplication with narrower folding passed 173 in 0.12 s. Stripping shallow additive shells reached 177 and widening search 178. Additional inner absolute-value search gave no gain and was removed.

Source shrank from 8,340 to 4,669 bytes, executable 51,368 → 51,064, code segment unchanged at 32,768, data including zero-initialized storage 6,029,312 → 3,129,344 and maximum RSS 3,833,856 → 3,555,328. Both depend on libSystem and libc++. See `confirm.summary` for versions. Python is used only for testing. Input files are `cases` and `confirm.cases`. Outputs, verdicts and timings use `.out/.log/.time` and `.confirm/.clog/.ctime`. The digest file is `SHA256SUMS`.

In a fresh copy of the original `second/` workspace run the following commands.

```sh
nice -n 15 python3 -B fresh.py >fresh.in
nice -n 15 sh bench.sh first ../solve.cpp
nice -n 15 sh bench.sh frozen
nice -n 15 sh repeat.sh
shasum -a 256 solve.cpp ../solve.cpp
```
