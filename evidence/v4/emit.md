# Checked frontend ablations and counterexamples

The 0.4 snapshot translated 24 tasks plus aux.boy totaling 24,477 bytes. Optimizations were frozen before evaluation. Reversing two patches in a temporary copy produced the control. The optimized build won all 20 interleaved pairs.

| Actual 0.4 sources | Control | FPL with self-comparison fix | Reduction |
|---|---:|---:|---:|
| Median frontend CPU | 6.840 ms | 4.336 ms | 36.6% |
| Generated C bytes | 78,140 | 53,235 | 31.9% |
| Generated C lines | 3,844 | 2,368 | 38.4% |

After one warm-up pair, fixed random order interleaved ten AB and ten BA pairs. Each fresh process measured CPU from before goodboy_translate through flushing to a null device, including file reads, checks and code generation. Both outputs passed Clang syntax checks on Darwin arm64, Apple Clang 21. Startup, backend compilation, linking and Linux/TCC development and runtime scores are outside this test.

[Paired data](emit-jobs.csv) · [Source digests](emit-jobs-sha256.txt) · [Output size](emit-jobs-sizes.txt)

## Design

The 0.3 frontend emitted a C temporary for every local read and literal and measured length before each formatted write. Three small program families with eight name and argument variations each totaled 10,990 bytes, covering arrays, branches, records, calls, loops, rank and fold. These 0.3 results precede the self-comparison fix. Sixteen rounds randomized variant order and discarded round 0.

| Variant | Median frontend CPU | C bytes |
|---|---:|---:|
| B baseline | 5.309 ms | 36,680 |
| F write short formats once, retry on overflow | 4.082 ms | 36,680 |
| P character-based operator precedence | 5.175 ms | 36,680 |
| L direct local bindings and integer and Boolean literals | 4.429 ms | 25,919 |
| FP | 4.202 ms | 36,680 |
| FPL | 3.448 ms | 25,919 |
| FPIL also inline selected pure integer operations | 3.364 ms | 24,189 |

Precedence alone helped little. FP versus F shows noise. FPIL saved about 0.08 ms more but widened expression composition and was dropped. Inlining comparisons triggered Clang errors for redundant parentheses in conditions and was discarded.

B, F, P and FP emitted identical C, yet backend `cc -O0 -c` median wall times ranged from 365 to 531 ms on the shared host. Treat these as observations only.

[Frontend](emit-front.csv) · [Backend](emit-clang.csv) · [Output size](emit-sizes.txt) · [Earlier tests](emit-tests.log)

## Semantic boundaries

- Callees cannot mutate caller bindings by reference. Array elements, fields, calls and operations that may fail still retain ordered temporaries to preserve alias and effect semantics.
- Every each loop snapshots its bound on entry. Updating the bound in the body cannot change iteration count. Fold and rank do likewise.
- Passing 64 maximum positive integer literals directly exceeded the old argument buffer estimate. The frontend now sums actual argument lengths.
- Comparing a local with itself triggered Clang's diagnostic. Snapshot one operand to preserve legal self-comparisons. Additional cases cover long strings, short-circuiting, mutable fold parameters, aliasing and four source-location diagnostics.

Version 0.3 with FPL passed semantics, calculator, programs, recurrences, typed_rank and regions. After the fix both modes ran tests/emit4.py. The independently built [0.4 host toolchain](emit-host-tests.log) passed emit4 and semantics with 8 runtime errors per mode and 24 frontend location diagnostics.

## Reproduction

Run at repository root with a nonexistent output directory. Builds run sequentially and temporary copies are removed. Check source digests for development changes.

```sh
python3 -B tools/emit4_jobs.py --read evidence/v4
python3 -B tools/emit4.py --read evidence/v4
python3 -B tools/emit4_jobs.py --out /tmp/goodboy-04-jobs
python3 -B tools/emit4.py --source build/repos/goodboy --out /tmp/goodboy-03-variants
python3 -B tests/emit4.py /path/to/build/goodboy
```

The 0.3 study used revision 325b281cab5050e1462957d8e2158fa9d59aa315. Add `--quick` for B and FPL smoke tests only. The 0.4 study uses tools/emit4.patch and tools/emit4-self.patch. If later frontend changes prevent reversal, rerun on the corresponding 0.4 snapshot.
