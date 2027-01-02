# Stack VM experiments

## Result on Linux

The [three-way GCC 14 run](vm-linux-block.json) compared the frozen 0.4 VM with two implementations built by the same compiler. The [summary](vm-linux-block.log) reports the median of each series and the median of paired ratios separately. Each candidate assembled the supplied program on every request. These are local comparisons, not official scores.

| Interpreter | Median per request (µs) | Paired speed ratio vs 0.4 | Wins |
|---|---:|---:|---:|
| 0.4, two cached stack words | 5575.98 | 1.000 | — |
| vm1, one forwarded operand | 5677.26 | 1.002 | 5/10 |
| vm2, adjacent operands and writes | 4067.83 | 1.382 | 10/10 |

## Why change the interpreter again?

A first attempt marked each adjacent get or push with the binary operation that consumed it. The producer passed its value to the arithmetic handler. The original operator remained available as a branch target. The change cut dispatches per loop from 29 to 23 and from 31 to 24 with rotate. It looked promising on Apple M4. The [first Linux test](vm-linux-first.json) measured only 1.003× with six wins out of ten. Changing the order of branches would still have left most stack traffic in place.

The second assembler identifies every jump target and records its new address during compaction. Inside a block it consumes up to two adjacent producers, right operand first. An operand can reference a writable slot, a literal or the checked stack. A binary result can go straight into the slot named by an immediately following set. A branch entering the set itself prevents that fusion. A second set still pops the older value. No operation crosses a branch target. The interpreter performs all runtime arithmetic, memory accesses and control flow. The ordinary and rotate programs need 12 and 13 dispatches per loop respectively, excluding the final halt.

The [differential suite](../../tests/vm3.py) exercises direct branches into a producer sequence, every binary operator, a load, a store and a set. It also covers live values across jumps and writes, a nonzero back edge, deep stacks, empty runs and rotations by 0, 31, 32, 63 and 4294967295. Both build modes and a build with ASan and UBSan each [matched 546 answers across 56 programs](vm-tests.log).

## Reproducing the comparisons

The [M4 results for vm1](vm-mac.json) used the same frozen 0.4 compiler for all variants, randomized order, one warmup and seven paired batches of five fresh requests. The ratios include child CPU time for startup and I/O. The separate control kept the same accumulator but disabled the annotations. These numbers motivated the Linux countercheck.

| Program | Loops | vm1 vs 0.4 | vm1 vs separate |
|---|---:|---:|---:|
| ordinary | 50000 | 1.252× | 1.252× |
| rotate | 37001 | 1.246× | 1.209× |
| ordinary | 22761 | 1.241× | 1.209× |
| rotate | 58113 | 1.275× | 1.242× |

Point BASE at the extracted original 0.4 research archive and CC04 at its built host compiler. The first command compares the current code to a version with separate set dispatches and the frozen VM. The temporary copy recovers the first experiment.

```sh
python3 -B tools/vm41.py --compiler "$CC04" --baseline "$BASE/fighters/goodboy"
work=$(mktemp -d)
cp -R "$BASE/fighters/goodboy/jobs" "$BASE/fighters/goodboy/changes" "$work"
patch -d "$work" -p1 < evidence/v41/vm-inline.patch
python3 -B tools/vm41.py --compiler "$CC04" --baseline "$BASE/fighters/goodboy" --fighter "$work"
rm -r "$work"
python3 -B tests/vm3.py --mode build
python3 -B tests/vm3.py --mode release
python3 -B tests/vm3.py --sanitize
```
