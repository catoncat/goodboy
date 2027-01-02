# Five solver implementations across three frozen evaluations

The [experiment roster](sessions.tsv) identifies five independent implementations and one application author. The implementations used separate workspaces on a shared machine. Isolation depended on the protocol and separate inputs. Three failed setup attempts produced no research artifacts and were excluded.

All five received the [same problem](prompts.md), [interface and limits](environment.md), 64 development tasks and a common judge. No prior policy, results, size target or algorithm were supplied. The solvers were frozen independently before comparison, then recompiled and evaluated serially. Development reports refer to implementation-specific working directories and synthetic tasks. This archive preserves each solver version, common results and generators for the shared tasks.

## Round 1

Each task exposes 12 rows and accepts one expression or an abstention. An independent judge checks 116 further rows. The primary metric is correct solutions, with a CPU target of roughly 3 ms per task. Attempt definitions and budgets vary. The [controlled ranking study](../guide/README.md) isolates candidate ordering.

| Solver | Correct / 92 | Wrong | Abstained | CPU µs/task |
| --- | ---: | ---: | ---: | ---: |
| A | 76 | 11 | 5 | 1917 |
| B | 75 | 14 | 3 | 1714 |
| C | 76 | 12 | 4 | 1147 |
| D | 75 | 14 | 3 | 1338 |
| E | 78 | 11 | 3 | 1150 |

[Expressions and first failures](round1/results.csv) · [Batch and source digests](round1/results.log)

The 92 tasks include 16 recombinations, 12 other tasks and 64 new tasks from the development generator. One recombination duplicated an earlier course task. All five passed all 16. The course was withheld from solver development. Sample agreement can still lead to errors.

## Round 2

After freezing revisions, both versions ran on a [reserve set](reserve.txt) of 100 course tasks withheld from the solvers and 64 newly generated tasks from another library. The course had appeared in the earlier learning study. One warm-up preceded three runs with identical-output checks. Mean subprocess CPU includes batch I/O. Compilation and judging were measured separately. Shared load can affect timings.

| Solver | Correct / 164, v1 → v2 | v2 wrong / abstained | Source bytes | CPU µs/task |
| --- | ---: | ---: | ---: | ---: |
| A | 149 → 150 | 9 / 5 | 8340 → 4669 | 1505 → 308 |
| B | 152 → 152 | 11 / 1 | 6609 → 4168 | 1349 → 640 |
| C | 154 → 156 | 8 / 0 | 10305 → 4971 | 691 → 134 |
| D | 153 → 154 | 10 / 0 | 6064 → 5687 | 985 → 373 |
| E | 155 → 154 | 10 / 0 | 7586 → 4692 | 753 → 255 |

[v1](round1/next.csv) · [v1 timing](round1/next.log) · [v2](round2/next.csv) · [v2 timing](round2/next.log)

C also lost two self-generated confirmation tasks in its [development report](round2/c/report.md). No version improved every distribution.

The toolchain's [search.c](../../../compiler/search.c) matches [C2](round2/c/solve.c) byte for byte. It stores subexpression outputs as columns over 12 points. For a maximum or minimum, at least one operand must match the target on the first row. Fix that column and use its first mismatch to index partners that must match the target there, then check all 12 rows. Addition, subtraction and multiplication infer partner values from three observations and intersect indices. Bounded search can miss valid expressions.

## Round 3

The [bicycle scheduler](../../../tests/native43/apps/first.boy) was available for development with the real toolchain. The [stereo processor](../../../tests/native43/apps/second.boy) stayed sealed until freeze. Both are independently written CLI applications with [functional and boundary tests](../../../tests/native43/apps/cases/NOTES.md). Each exposes six integer observations. The experiment does not synthesize complete scheduling, audio or file processing, and includes no production data.

The compact scorer alone passed 5/6 on the first application. Input (−1, 0) refuted the first guess for observation 4. [E1](../transfer/discovery/e-4.log) and [C2](../transfer/c2/c-4.log) gave the same correction. The built-in combination reached [6/6](../transfer/first/results.csv). On the second application all [five frozen solvers](round3/blind/results.csv) and the [original built-in solver](../transfer/second/results.csv) passed **5/6**. None found the floor operation in the original integer grammar. Application costs include building the source, observing the entire domain, retries, generation, recompilation and comparison. The timings above cover only batch search in rounds 1 and 2.

After unsealing, [transfer.h](../../../compiler/transfer.h) gained a solver for inequalities of the form d·z ≤ a·x+b·y+c ≤ d·z+d−1 for positive denominator d. Boundary differences narrow a and b. Intersecting intervals from every observation determines candidates for c. This path reads the full grid, changing both information and search space. It recovered the [floor-rounded center channel](../transfer/repaired/native-1.boy), including negative odd sums. The [revised result](../transfer/repaired/results.csv) is a post hoc regression. Checks also include [140 random grids and 21 counterexamples](../transfer/bands.log). Values, denominators and rational affine expressions outside the supported bounds can still fail.

## Replay

Run serially from the research archive root with C11, C++17 and Python 3. Timings vary. The per-task tables omit timing. External solver paths disable the built-in full-grid method.

~~~sh
make -s kit
D=$(mktemp -d)
E=evidence/native43/field
T=tests/native43
nice -n 15 python3 -B "$T/fields.py" first "$D/r1.csv" "$E"/round1/*/solve.c*
nice -n 15 python3 -B "$T/fields.py" second "$D/retest.csv" "$E"/round1/*/solve.c*
nice -n 15 python3 -B "$T/fields.py" second "$D/r2.csv" "$E"/round2/*/solve.c*
cmp "$D/r1.csv" "$E/round1/results.csv"
cmp "$D/retest.csv" "$E/round1/next.csv"
cmp "$D/r2.csv" "$E/round2/next.csv"
nice -n 15 sh "$T/apps/verify.sh"
nice -n 15 sh "$T/apps.sh" "$D/r3" second "$E"/round3/*/solve.c*
cmp "$D/r3/results.csv" "$E/round3/blind/results.csv"
nice -n 15 sh "$T/apps.sh" "$D/new" second native
cmp "$D/new/results.csv" evidence/native43/transfer/repaired/results.csv
nice -n 15 python3 -B "$T/bands.py"
~~~
