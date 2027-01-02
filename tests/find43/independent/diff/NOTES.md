# Differential discovery regression

Run here in a writable directory with the absolute path to a built kit. The Python 3.11 standard-library script cleans up temporary outputs.

```sh
nice -n 15 python3.11 -B diff.py /absolute/path/to/goodboy
nice -n 15 python3.11 -B diff.py /absolute/path/to/goodboy --release --seed 731 --count 64
```

Compare automatic discovery, `--discovery=source` and ordinary functions with both annotations removed against independent Python expectations. Isolate traps by process and check exit code, output and error. Automatic mode also checks verification counts and trap fallback in `--explain`. Failures exit 1 with the function and call for runtime mismatches. `--count 0` runs just the 11 directed cases.

Coverage includes nested shadowing, branch-local slot reuse, else-if chains, short-circuiting, wraparound, bits, dynamic shifts, division and remainder by zero, unused initializer traps and 1–4 dimensions. Exhaustive domains include a 4096-point box. Outside samples cover single-axis overflow, 31/32/33, high bits and all-axis maxima.

| Snapshot | Functions | Verified optimization | Inside | Outside | Result |
|---|---:|---:|---:|---:|---|
| Default build | 27 | 23 | 4542 | 907 | PASS, 1.29 s |
| Release seed 731 | 75 | 68 | 5232 | 2683 | PASS, 1.53 s |

Each group included 16 expected traps. Three functions fell back for in-domain traps. No optimization-specific runtime mismatch appeared. A temporary `<=` mutation of the first generated C axis guard exposed `lazy(7u,4u)` returning 5 instead of 4 and `outer(4u)` missing division by zero.

## Shared compile issue

Seed 731 reduced to `xor.boy`. All modes passed check but build exited 1. Clang's `-Wxor-used-as-pow` warning for `2u ^ 32u` became an error under the snapshot's `-Werror`. Expected XOR is 34. The random generator adds zero to such left literals to keep other cases running.

```sh
nice -n 15 /absolute/path/to/goodboy check xor.boy
nice -n 15 /absolute/path/to/goodboy run xor.boy
```
