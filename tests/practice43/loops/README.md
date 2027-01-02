# Inferring new loops from successful action sequences

This within-family extrapolation derives executable Goodboy methods from successful programs. The problem adapts the [four-sided display](../../action43/independent/3/moon.boy). The mechanism and larger solutions were known during design, so this is a development check.

From the repository root build the kit, run with Goodboy and the shell alone, then add an independent Python standard-library check. Set `GOODBOY` to override the compiler. Private temporary outputs are removed on exit.

```sh
make -s -j1 kit
sh tests/practice43/loops/run.sh
sh tests/practice43/loops/run.sh check
```

## What experience supplies

- The [mechanism](mechanism.boy) retains a starting orientation and motor direction. Variants cover 3–8 faces, reordered actions, faults and changed goals. Train on ordinary 3- and 4-face solutions followed by reversed 4- and 5-face solutions, with deadlines 8, 15, 15 and 24. Compile and execute all four. Supply actual actions, number of starts and ordered action names.
- The assumed pattern uses two silent actions, beginning and ending with A. Count B between consecutive As, combine equal consecutive gaps into runs, and assume gap sizes and run lengths vary linearly with the number of starts. A reordering counterexample motivated grouping examples by relative action ID. These are supplied assumptions.
- The [learner](learn.boy) identifies roles and runs, fits gap sizes and repetitions, emits two loops and a `.boy` function selecting by action order. It sees only public data and successful traces. The script prints the code.
- The [executor](execute.boy) tries role bindings. It prints `witness 0` and the silent sequence only if every true start executes legally, on time and reaches the goal. Zero observations is minimal. Otherwise it prints `abstain` and exits 4, leaving regular search available. It does not replace the tie rules of `goodboy plan`.

## Controls

The [judge](compare.py) finds the shortest silent deadline and lexicographically first shortest sequence in two directions. Forward search maintains two position sets by wiring. Reverse search takes action preimages from the target. Both use bitsets, ignoring observations and shields that affect only observations. At the minimum deadline no spare step remains, so the first shortest silent sequence is canonical for these cases. Check each starting orientation and direction separately.

| Order and faces | Original | Forward edges | Reverse edges | Attempted steps | Individual step calls |
|---|---|---:|---:|---:|---:|
| Ordinary 5 | Solved | 440 | 262 | 62 | 530 |
| Ordinary 6 | Solved | 1566 | 672 | 84 | 898 |
| Ordinary 7 | Unknown | 5326 | 1484 | 110 | 1410 |
| Ordinary 8 | Unknown | 17612 | 2914 | 140 | 2090 |
| Reversed 6 | Solved | 1546 | 672 | 35 | 420 |
| Reversed 7 | Unknown | 5280 | 1484 | 48 | 672 |
| Reversed 8 | Unknown | 17512 | 2914 | 63 | 1008 |

Attempted steps include failed bindings and successful paths. A step can require many `step` calls. A bitset edge has a different cost. No wall-time improvement is claimed. Training programs, extraction and recompilation cost extra. Tie behavior needs separate verification on new tasks.

- Copying the four-face sequence with role rebinding solved none of seven.
- The ordinary loop completed all seven but broke the lower-ID rule in all three reversed cases. Adding reversed experience matched both canonical searches on all seven and all 24 action permutations with renamed actions and reversed starts for eight faces.
- A separately compiled [handwritten formula](manual.boy) based on known answers matched results, attempted steps and per-start checks. Inference saved writing the formulas, with no demonstrated advantage over this specialized formula.
- A tick short on eight faces, a clamp failure under reverse wiring and target face 1 all blocked the candidate. The changed target is feasible in 64 ticks, so abstention does not prove impossibility. For four faces in eight ticks, regular search finds a two-observation worst-case policy after abstention.
- Even with reversed experience an extra tick breaks ties on ordinary seven faces. The 48-tick sequence starts by clamping. With 49 ticks a lower-ID jog leaves the full set unchanged and can precede that sequence. Replaying 48 ticks guarantees zero questions but violates the default ordering. This demonstrates candidate generation and checking only.
