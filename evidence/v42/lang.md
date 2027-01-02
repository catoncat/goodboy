# Translation cost and failure paths

## Frontend

Version 0.4.1 traversed source again after tokenization to locate newlines, join operators and distinguish fractions from fields. The new pass records positions, recognizes adjacent tokens and measures storage as it reads. It copies tokens by offset, reuses allocated C names for locals and writes expressions into free arena space, growing and retrying on overflow. Declaration scanning reuses validated brace pairs.

Hold the 25 files from 0.4.1 fixed and replace only `compiler/frontend.c`, `compiler/checked.h` and `compiler/expressions.h`. [emit41.py](../../tools/emit41.py) interleaved 20 pairs. Process CPU μs cover one translation including input, checks, generation and output, excluding startup, backend compilation and linking.

| Host and compiler | Original median | New median | New faster |
|---|---:|---:|---:|
| [Debian ARM64 · GCC 14](frontend.json) | 978.0 | 821.2 | 20/20 |
| [macOS ARM64 · Apple Clang 21](lang-emit-apple.json) | 2329.5 | 2179.0 | 17/20 |

Input and frontend SHA-256 values matched across hosts. Both frontends emitted byte-identical C of 40,433 bytes for the main program and 42,728 for variants. The [differential tool](../../tools/lang42.py) mutates one source at a time and compiles all modules. Of [240 fixed-seed mutations](lang-diff.json), 24 passed and 216 failed with identical exit status, stdout and diagnostics. Run `python3 -B tools/lang42.py /path/to/extracted-0.4.1-research`.

[Boundary tests](../../tests/lang42.py) cover empty modules, zero, embedded NUL, empty strings, multiline comments, paired punctuation, decimal and field ambiguity, oversized strings, 95-byte identifiers, depth 256, raw token count and the 1 MiB source limit. Counts precede merging. When the excess character and preceding token lie on different lines, diagnostics now cite the excess character's line. All 23 tests passed on ordinary and ASan/UBSan frontends.

## Control flow after failed checks

Runtime `fail` always calls `exit(2)`. Earlier declarations allowed callers to assume a return to accesses after guards such as `if (index >= size) fail(...)`. C11 `_Noreturn` records the actual behavior in declaration and definition while preserving checks and diagnostics.

A [four-way Linux GCC ablation](attrs.log) compared original, nonreturning only, allocation attributes only and both. Nonreturning alone gave median paired speedups of 1.452× on parse and 1.053× on trees, each winning all 5 pairs. VM reached 1.001× and lru 0.960×. Allocation attributes lacked consistent benefits and constrained arena reuse. Only the nonreturning declaration stayed. These short tests cannot predict overall scores.
