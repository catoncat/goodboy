# Transfer to different sequence problems

The same learner passed two of three held-out tasks, using 15 states for strings and 212 for connectivity. Scheduling exhausted the cap. Only one graph distribution showed a clear speed gain. Both generated programs were slower than handwritten baselines when averaging equally across distributions.

## Learning distinctions

The [protocol](protocol.md) separates specifications, judges and handwritten Goodboy baselines from the learner. A [manifest](cross-freeze.json) records files and budgets. The [learner](../../tools/remember/learn.py) gets alphabet size, whole-string scores and candidate verdicts without task names, internal judge state, baseline source or timing.

For history h, use suffix increments F(h+s) − F(h) modulo 2³². Temporarily merge histories agreeing on sampled suffixes, then append each symbol to a representative to infer state and step score. Binary search on the shortest failed example locates an incorrect merge and a new distinguishing suffix. For example, empty and 0 both score zero. Counterexample 010 exposes suffix 10, which adds zero and two respectively.

## Budgets and controls

Each method has 40,000 distinct strings, 800,000 queried symbols, 96 checks, 256 control states and 100,000 state pairs per check. Cache hits cost no additional queries. Learning CPU includes queries and checks.

| Task | Strings | Symbols | Checks | CPU ms | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| [Overlapping patterns](strings.json) | 185 | 1,005 | 5 | 1.30 | 15 states |
| [Connectivity after one edge failure](graph.json) | 26,928 | 165,689 | 15 | 86.27 | 212 states |
| [Single-machine scheduling](optimum.json) | 21,652 | 172,487 | 15 | 47.40 | State cap |
| [Parenthesis control](overflow.json) | 8,687 | 799,945 | 92 | 367.72 | Next query exceeds symbol cap |

Absolute scores exhausted the state cap on all three tasks even with counterexamples. With increments, length-order suffixes solved strings only. Random seed 0 solved strings and graphs. Two other seeds solved only strings. On graphs seed 0 used 27,663 queries and 77.86 ms versus 26,928 and 86.27 ms with counterexamples. Fewer queries can still cost more time. Enumeration and random controls received pass/fail only.

All six scheduling methods failed. The [reference](../../tools/remember/holdouts/optimum.py) has five bounded reward differences, so budget exhaustion does not rule out finite state. Only the primary method ran on parentheses. Distinct unmatched depths are separated by enough closing parentheses to exhaust the shallower one. No fixed additive controller suffices.

## Proof boundary

The [verifier](../../tools/remember/judge.py) explores reachable pairs of learned and reference states by breadth-first search, comparing each symbol's increment. Equal empty scores and matching reachable transitions establish all-length equivalence relative to that reference. Final checks expanded 1,093 pairs and 3,279 edges for strings, 256 pairs and 2,304 edges for graphs.

The [driver](../../tools/remember/study.py) independently compares direct definitions on all strings through length four, every nonempty prefix of three 197-symbol words and long inputs. Short and prefix checks totaled 712, 7,972 and 2,146, including duplicates. Full outputs were compared batchwise. These checks alone prove neither reference correctness on every input nor state minimality.

## Runtime and build cost

Each macOS ARM64 batch contained six strings and 304,944 symbols per distribution. Eight alternating runs after warm-up reused each batch, one process per run. Entries are paired median handwritten/generated CPU ratios. The last column gives the geometric mean.

| Baseline | Uniform | Stable or repeated | Oscillation or long deployment | Mean |
| --- | ---: | ---: | ---: | ---: |
| [Shift-And](../../tools/remember/holdouts/strings.py) | 0.9342 | 0.9360 | 0.9288 | **0.9330** |
| [Graph bitsets and reachability](../../tools/remember/holdouts/graph.py) | 1.0461 | 0.9985 | 0.9238 | **0.9882** |

Generated graph code won all eight uniform runs but only one long-deployment run. The handwritten method skips repeated reports and recomputation once all ten station pairs tolerate edge failure. Scheduling timed only the handwritten eight-slot circular dynamic program.

| Program | Table u32s | Build CPU ms | Binary bytes | Median RSS KiB |
| --- | ---: | ---: | ---: | ---: |
| Handwritten strings | — | 107.82 | 74,480 | 2,136–2,144 |
| [Generated strings](strings.boy) | 45 | 103.95 | 74,480 | 2,144 |
| Handwritten graph | — | 109.88 | 74,480 | 2,144 |
| [Generated graph](graph.boy) | 1,908 | 309.17 | 91,008 | 2,160 |
| Handwritten scheduling | — | 103.34 | 74,480 | 2,136–2,144 |

Each generated program packs successor and increment into one lookup per symbol. Graph source grew from 1,731 to 41,783 bytes. JSON files retain single builds, CPU, wall time and memory for each task.

## Replay

Regenerate the report and compare with the [first log](cross.log) without retiming.

```sh
python3 -B tools/remember/study.py report \
  evidence/memory/strings.json evidence/memory/graph.json \
  evidence/memory/optimum.json evidence/memory/overflow.json
```

For a full run use a fresh copy with the original manifest, then `make -j1 kit` and `python3 -B tools/remember/study.py test`. The driver checks the digests, derives deterministic seeds from the manifest and overwrites results. Timing depends on load.
