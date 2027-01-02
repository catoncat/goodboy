# Adversarial discovery checks

Run here with a writable workspace. Exit 0 means pass, 1 indicates a failed check and 2 indicates an argument or environment error.

```sh
nice -n 15 python3.11 -B adversary.py /path/to/goodboy --plain
nice -n 15 python3.11 -B adversary.py /path/to/goodboy
nice -n 15 python3.11 -B adversary.py /path/to/goodboy --case divfirst
```

Fifteen programs and independent Python oracles cover 9,497 in-domain points and 103 outside. Cases exercise short-circuiting, 12 levels of shadowing, precedence, wraparound, per-axis bounds, rare exceptions, unused bindings and double traps. A fixed-seed 256-leaf tree stresses fallback without ruling out a shorter expression.

Default checks cover discovery and `--discovery=source` across check, build, release, emit and run, plus 37 invalid declarations or bodies. Normal inputs run in batches. Isolated traps require exit 2, empty stdout and the exact first error. Only check counts rejections. Emit checks for `--explain` diagnostics and prints an excerpt, without proving the explanation or fallback correct. `--case` isolates one program and skips invalid fixtures.

The original snapshot passed `--plain`. Build and release each matched 9,565 values and 35 traps. Run matched all normal results, check rejected ten ordinary syntax or type errors and emit succeeded. Injected faults changed `shadow(1,0)` from expected 10 to 11 by replacing XOR with OR, and reversed the first trap in `divfirst(0,1)` from division by zero to shift error. Both were detected. That snapshot rejected discover declarations, leaving both annotated modes and 27 additional rejections untested there.
