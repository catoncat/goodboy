# Cross-task evaluation

After building the toolchain, run `sh tests/native43/growth.sh "$(mktemp -d)" build/goodboy` from the repository root. Paths below refer to the output directory. The archive retains source, snapshots, summaries and the compilation index `verified.csv`. The script regenerates inputs, executables and outputs.

Each process sees only the first 12 examples in `cases/ID.sample`. The full 128 rows in `cases/ID.txt` use seed 849221 plus the task number. Check a candidate with `bin/judge "$prefix" < cases/ID.txt`. In `train.csv` and `exam.csv`, `pass` means all rows agree, `wrong` ends with the first failing row, x, y, predicted and expected values, and `none` means no candidate.

Training uses `grow` in task order. The snapshot counts previous training tasks. Verified solutions alone update three stores with all 128 rows. Read-only snapshots at 0, 10, 50 and 100 tasks support 16 × 4 × 6 evaluations. The fixed policy reads an empty store. Cache and whole read `whole`, open reads `open`, and grow and plain read `grow`. Tests never update memory. Columns give search CPU in µs, pre-search library bytes and generated source bytes.

Generated files follow `source/phase/snapshot-mode-ID.boy`. Each successful test has a compilation record in `verified/index.csv`. Byte-identical sources share a binary after a `cmp` check. Every run receives alternating x and y from `cases/ID.in`. Check all rows with `cmp cases/ID.expected verified/snapshot-mode-ID.actual`. Missing output, compilation failure or mismatches abort the evaluation.
