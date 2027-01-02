# Shorter checked expressions

Archive SHA-256 `092dca906331657f99b271dd24c30efe1e2f66886ffaf8eb5523d52ab41e160d` supplied all 25 source files in both arms. Use `python3 tools/emit41.py /path/to/extracted/research/tree` to compare that baseline to the working tree. The tool builds both frontends with the same compiler, verifies the generated C, then runs 20 order-balanced pairs after warmup. Times measure process CPU from translation through flushing stdout to the null device. This excludes process startup, downstream compilation and linking.

| Variant | C bytes | C lines | Median µs before | Median µs after | Faster pairs |
|---|---:|---:|---:|---:|---:|
| Emitter changes in the frozen tree | 53,679 → 37,920 | 2,397 → 1,653 | 3,045.5 | 2,108 | 20/20 |
| Working tree including parser cleanup | 53,679 → 37,874 | 2,397 → 1,651 | 2,900 | 1,951 | 20/20 |

The first row records a development snapshot before the syntax cleanup and literal data hook. Baseline timings differ across runs. Compare within each row. Raw pairs and fingerprints are in `emit-isolated.json` and `emit.json`.

The main hypothesis was that most temporary variables preserved no observable ordering. The emitter now splices bounded, nontrapping expressions and the final operation immediately consumed by a statement. Array reads still snapshot their value before an alias can mutate the slot. Assignment evaluates and checks the slot before calling the RHS. Trials with just formatting, token storage and literal escaping still emitted 2,397 lines. Adding pure expression lowering reduced that to 2,002. Capturing fewer redundant array and record values lowered it to 1,870. Direct final operations and field projections brought the count to 1,653.

The isolated compiler passed the frozen test suite with 480 answer comparisons. Run `python3 tests/emit41.py build/goodboy` to exercise both modes on cross-file calls, aliases, early bounds failure, short circuit, long chains, leading zeroes and literal bytes.

An exploratory full-build check on macOS used the frozen shell driver and library objects with each frontend built at -O2. The driver ran `goodboy build` on the same 25 files with Clang -O0, including process startup, native compilation and linking. After one warmup pair, eight alternating pairs took median 271.5 and 245.5 ms wall time. All eight favored the new frontend, with large system load variation. See `emit-build-ms.json`. These measurements do not predict official Linux scores or the native developer backend.
