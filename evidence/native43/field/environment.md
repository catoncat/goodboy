# Integer program inference protocol

The input contains batches of 12 decimal triples `x y f` per task, read until EOF. Each task requires a binary integer program using `x y 0 1`, arithmetic `+ - *`, maximum `m`, minimum `n` and unary absolute value `a`. All intermediate values must fit signed int64. Emit one whitespace-free prefix expression of at most 95 bytes or `?`, followed by one space and a decimal attempt count. Each solver documents how it counts attempts.

The independent judge checks 116 further points. One mismatch counts as wrong, while abstention is tracked separately. The primary objective is correct solutions. Report mistakes, CPU time and resource use. The warm-batch target is approximately 3 ms CPU per task.

## Build and validation

Use a self-contained `solve.c` or `solve.cpp` with `cc -O3 -std=c11` or `c++ -O3 -std=c++17`, linking `-lm`. No extra arguments or input are required. The development batch `dev.in` contains 64 tasks. Each file from `dev/1.txt` to `dev/64.txt` contains all 128 rows. Compile `cc -O2 judge.c -o judge` and run `./judge 'prefix' < dev/1.txt`. Exit codes are 0 for agreement, 1 for a mismatch and 2 for invalid syntax. Development inputs range from −12 to 12. Verification extends to −28 through 28 and may change the mathematical distribution.

Development was isolated from evaluation inputs and external resources. Task IDs, dataset recognition, seeds, stored answers and model services were excluded. The single-threaded development budget was about 45 s CPU with `nice -n 15`, 160 MiB memory and 40 MiB disk. Preserve the implementation, attempt definition, reproduction steps, development data and `shasum -a 256 solve.*` before evaluation.
