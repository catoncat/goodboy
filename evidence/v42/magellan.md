# Magellan experiment on periodic ranking for round-robin orders

**Research only. Goodboy 0.4.2 excludes these changes.** The [Magellan paper](https://arxiv.org/pdf/2601.21096) inspired local Goodboy measurements. No CompilerBench match was run. Speedups cannot predict Peak, leaderboard scores or the probability of beating TAS.

Across two held-out applications, adding a compiler proof alone yielded **1.130×** paired CPU speedup. Adding the periodic kernel with `period` yielded **1.354×** over the original and **1.199×** over proof alone. The measurable gain came mainly from finding exploitable program structure. Four selection policies produced identical binaries on each program, so their relative merits remain unresolved. The original order-processing application showed no clear speedup.

## Experimental design

In [Chen et al., sections 2 and 3 and appendices](https://arxiv.org/pdf/2601.21096), a model rewrites the logic that gathers information and selects actions, an ordinary program tunes numeric parameters within a fixed template and the compiler separately checks legality. Global objectives and local feedback inform later rounds. The selected policy ships as ordinary code.

- Figures 2–3 compare two 1.5-day searches. Using 38 fixed features reduced an internal application's binary size by 4.27%. Direct access to LLVM APIs gave 5.23%. These figures measure size and cannot predict Goodboy runtime. Here one policy sees only n and width. Another examines recurrence, stride and period.
- In figures 4–6, neither of two independent searches beat the Clang speed baseline from scratch. Continuing from an earlier winner improved it by 0.61%. The experiment here kept the first policy, added actions in round two, tested removal of old conditions and compared final executables to separate timing noise from policy differences.
- Appendices A and B describe call and deletion costs and hotness decisions. This study borrowed the separation between revising executable policies and checking their semantics. Local tools ran the study without AlphaEvolve or access to the internal workloads.

## Isolating the failure

The [order program](../../tests/dispatch42.boy) assigns arbitrary items and quantities to eight packing lines in turn, prints a stable picking list by line, then reports the total and cursor for the next batch. The key generator is two lines long.

```goodboy
lane = (lane + 1u) & 7u;
yield lane;
```

The [original C](dispatch.log) uses `RC_PROVEN_RANK_WITH` with width 2³². The compiler knows a bound for the bitwise AND but loses it when reading the mutable local again. Even a width of eight leaves the sequence structure unused.

The [frontend patch](masked-rank.patch) accepts a single side-effect-free additive update, an exact outer low-bit mask and an unmodified yield. For mask 2ᵖ−1, 1 ≤ p ≤ 31, set s = 32−p and store x shifted left by s in h. Unsigned 32-bit `h += c << s` followed by `h >> s` discards bit p and higher by overflow, allowing reuse of `RC_PROVEN_AFFINE`. The output length fixes the iteration count. Only nonempty runs write the cursor back. Initial value 9 with mask 7 and length 0 must retain 9. Propagating an ordinary affine proof across the mask could miscompile `((x+1)&7)+1`.

Changing only the frontend in a [whole-program test](masked.log) gave 0.971× and 1.009× over 12 paired rounds at 53 and 4,093 orders, winning only 5 and 7 rounds. [Splitting the workload](../../tools/dispatch_parts42.py) showed no reliable gain from removing per-line output either.

| [Second breakdown](parts.log) | Original CPU μs | Proof CPU μs | Paired speedup | Wins |
|---|---:|---:|---:|---:|
| 4,093 orders, full output | 12,489 | 13,020.5 | 0.980× | 6/12 |
| Same orders, summary only | 6,146.5 | 6,721 | 0.924× | 4/12 |
| 60 scheduling requests, fold full permutation and cursor | 11,574 | 11,193.5 | 1.068× | 10/12 |

CPU values are process medians. Paired subtraction on the original showed that details cost 5,407 μs more than the summary. The scheduling test also changed scale and consumption, precluding a direct estimate of sorting cost. Could the proven recurrence produce the permutation directly?

## Counterexamples that changed the available actions

1. **Width overstates period.** Additive stride d and width W = 2ᵖ give P = W / gcd(d, W). In [round one](mag-first.json), zero-based case 38 had n = 4,095, W = 16,384 and d = 4,096. Only four slots mattered. The width rule skipped the kernel at a median 14.8 μs versus 0.8 μs for the period rule. Always trying it also worked, at 0.7 μs.
2. **A full cycle determines the permutation.** [cycle.h](../../tools/mag42/cycle.h) takes stride b from the proven high-bit recurrence. Once aligned, stripping trailing zeros gives an odd step that visits each effective slot exactly once per period. Record first positions and emit indices spaced P apart in slot order. Double-copy the first cycle of keys and truncate to length. `reverse` reverses only equal-key indices. Require multiplier 1, shift 1 through 31, nonzero stride with low s bits zero, P ≤ n and P ≤ 65,536. The first-position table occupies at most 128 KiB. Any failed precondition or allocation falls back.
3. **A partial cycle can be ordered.** With n = 2,047, W = 2,048 and d = 2,047 each step moves back one slot. Every first-round policy fell back for want of the last element. After removing invariant low bits, stride ±1 splits at most once per lap. [rotate.h](../../tools/mag42/rotate.h) concatenates two monotone index runs for up to one lap and calculates first positions directly for multiple laps without allocating a table. In [round two](mag-freeze.json) case 25, affine and cycle-only both took 2.25 μs versus 0.25 μs for rotation. On eight-element case 0 the corresponding amortized estimates were about 18, 25 and 5 ns per call.

Both kernels generate every key, the complete stable permutation and the final state. The policy orders attempts. Each action checks its own preconditions and can return to the affine path. Decisions use no program names, task names or external input files.

## Matched evaluation budgets

The [training script](../../tools/mag42/train.py) generated 64 synthetic recurrences across six bit widths and varied starts, strides, repeat rates and lengths. The [timer](../../tools/mag42/train.c) reuses output arrays in one process, including decisions and internal allocations but excluding frontend, startup, outer allocations and downstream work. Each run first compares keys, permutation and final state with the original affine path. Cases and candidates shuffle every round. Each case repeats 1 + ⌊40,000/n⌋ times. Ratios use cross-round median CPU per call, aggregated geometrically over 64 cases.

[Round one](mag-first.log) tested the cycle kernel with [the initial policy](../../tools/mag42/stage1.h) over 20 configurations × 64 cases × 3 rounds, giving 3,840 timings. Width tuning chose unconditional attempts at 2.4847×, the period rule gave 2.4686× and a separate unconditional control gave 2.4941×. Measuring period had no clear independent benefit.

[Round two](mag-freeze.log) added rotation for 34 configurations × 64 cases × 5 rounds, giving 10,880 timings. The baseline was the **in-process affine kernel**. Each tunable family had six choices and 1,920 timings. Each fixed action had 320 timings. Evaluation counts matched within tunable families. Development time and total runtime were unconstrained.

| [Policy](../../tools/mag42/policy.h) | Frozen condition | Training speedup |
|---|---|---:|
| 0 affine | Skip new actions | 1.0000× |
| 1 threshold | n/W percentage threshold 0, try cycle | 2.5242× |
| 2 fixed | Minimum length 0, then check n ≥ W, W > 65,536 or 16n < W | 2.4173× |
| 3 period | n/P percentage threshold 100, try after a full cycle | 2.5204× |
| 9 cycle | Always try cycle | 2.4982× |
| 4 observed | Inspect direction and period, threshold 0, try eligible rotation first for n ≤ P | 6.2030× |
| 7 simple | Try rotation first if n ≤ W or W ≤ 512 | 6.2099× |
| 5 cascade | Always try rotation then cycle | 6.1200× |
| 6 rotate | Try only rotation | 4.5758× |

Families 4 and 7 may try cycle if rotation misses. Both used the same six thresholds. Expanding the action set changed outcomes substantially over family 1, while simple selection, extra observation and cascading differed little. Many training cases used ±1 strides or extreme lengths. The 6.21× result should stay confined to this distribution.

## Held-out applications after freezing

The [manifest](mag-freeze.sha256) records digests for kernels, policy, C trainer, holdout generator and training results. The [application harness](../../tools/mag42/compare.py) verifies four C sources and headers. The first 64 bits of the training JSON digest give seed 14545058332762640196. The generator already contained program sources and request lengths. Only initial states were randomized. Neither application's timings informed tuning. The scope is two applications outside training, with inputs fixed after freezing.

- [panorama](../../tools/mag42/holdout.py) smooths radar readings by azimuth and sums power over the quarter turn before the last beam. Stride 53, width 2,048. A time-ordered dictionary provides independent answers.
- [timeline](../../tools/mag42/holdout.py) computes bytes for an edit-history index with newer revisions first at equal timestamps. It covers ordinary marks, long recordings and pauses. An independent reference groups newest-first records and measures delta encoding. The new frontend recognized two of three tasks.
- Earlier controls `plan` and `dispatch` are excluded from the holdout aggregate.

One Darwin release driver built all variants. Each ran once before eight measured rounds in randomized then reversed pairs. Every run used a fresh process and checked all stdout. Each held-out application repeated 12 distinct requests 16 times, 192 requests total. Times are **whole-process** median CPU including startup and application work. Ratios are medians of within-round baseline/candidate pairs. Dividing the two time columns gives a different statistic. See [application log](mag-app.log) and [round data](mag-app.json).

| Program | Release μs | Proof μs | Period μs | Period vs release | Period vs proof | Wins vs release |
|---|---:|---:|---:|---:|---:|---:|
| panorama | 6,494 | 5,489 | 5,110 | 1.275× | 1.068× | 8/8 |
| timeline | 6,917 | 6,430 | 4,882 | 1.438× | 1.345× | 8/8 |
| plan, 160 requests | 4,970 | 3,947 | 2,516 | 1.953× | 1.577× | 8/8 |
| dispatch, one batch of 4,093 | 7,384 | 7,330 | 7,424 | 1.010× | 0.998× | 5/8 |

Geometric means weight the first two rows equally against **release** from the same session.

| proof | threshold | fixed | period | cycle | observed | simple | cascade | rotate |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.130× | 1.325× | 1.353× | 1.354× | 1.331× | 1.326× | 1.335× | 1.340× | 1.121× |

**Binary digests challenge the policy comparison.** Across all four applications `variants.*.binary` was identical for `threshold`, `fixed`, `period` and `cycle`. On the holdouts `simple` and `cascade` matched them too. The external compiler can eliminate known constants and unreachable paths. Differences between identical binaries measure noise. Rotation alone at 1.121× also failed to exceed proof alone at 1.130×. The holdouts support the periodic kernel, with no established extra application-level benefit for rotation or more complex decisions.

## Costs and independent checks

- Frontend size rose from 155,032 to 155,064 bytes. Original, proof and period executables for `panorama` were 74,512, 91,040 and 91,040 bytes, with median peak RSS of 2,272, 2,288 and 2,288 KiB. All three `timeline` builds were 74,624 bytes. Build CPU from original to period rose from 132,907 to 150,702 μs and from 118,099 to 166,615 μs respectively. A single build per variant cannot estimate overhead precisely.
- [Frontend legality](mag-legality.log) covered 5 acceptances, 19 fallbacks and 2 diagnostics. An independent Python reference checked 1,963 accepted answers and 3,078 fallback answers. Invalid dynamic shifts still fail. Cases included bounds posing as constants, a state also used as length, aliases, shadowing and observable effects.
- [Cycle checks](mag-cycle.log) passed 1,464 acceptances and 504 fallbacks including failed allocations under optimized builds and ASan/UBSan. [Rotation checks](mag-rotate.log) passed 1,684 acceptances and 12 fallbacks. Both C harnesses generated keys sequentially, used independent `qsort` and compared the permutation, tie order and final state. Fallback left outputs untouched.
- [Order and language regressions](masked.log) checked 27 lists and 6 malformed inputs in development and release for both frontends. The experimental one also passed 12,489 typed rank answers, 640 recurrence results and 12 diagnostics per mode.

## Reproduction

Run at the root of the research tree. First verify the digests and recalculate stored measurements.

```sh
shasum -a 256 -c evidence/v42/mag-freeze.sha256
python3 -B tools/mag42/train.py --read evidence/v42/mag-first.json
python3 -B tools/mag42/train.py --read evidence/v42/mag-freeze.json
python3 -B tools/mag42/compare.py --read evidence/v42/mag-app.json
python3 -B - <<'PY'
import json
with open('evidence/v42/mag-app.json') as f:
    programs = json.load(f)['programs']
for name, row in programs.items():
    variants = row['variants']
    digests = {variants[k]['binary'] for k in ('threshold', 'fixed', 'period', 'cycle')}
    assert len(digests) == 1
    print(name, *digests)
PY
```

Build the experimental frontend in a temporary directory and run independent checks using a C compiler, Python 3.10+ and `patch`.

```sh
make -s -j1 kit
python3 -B - <<'PY'
from pathlib import Path
import subprocess, sys, tempfile
sys.path.insert(0, 'tools/mag42')
from compare import frontend
with tempfile.TemporaryDirectory() as d:
    work = Path(d)
    kit = frontend(work)
    subprocess.run([sys.executable, '-B', 'tools/mag42/legality.py', kit/'goodboy'], check=True)
    for test in ('check', 'rotate_test'):
        exe = work/test
        subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                        'tools/mag42/'+test+'.c', '-o', exe], check=True)
        subprocess.run([exe], check=True)
PY
```

For new timings reuse the archived frozen record to reproduce the same requests. Save new training results separately. Generating requests from them would change the seed with the measurements. The trainer includes `stage1.h` before compiling with `--stage 1`. Its digest matches the original `policy.h` from round one.

```sh
lab=$(mktemp -d)
sh tools/masked42.sh
sh tools/masked42.sh --parts
python3 -B tools/mag42/train.py --stage 1 --rounds 3 --out "$lab/first.json"
python3 -B tools/mag42/train.py --stage 2 --rounds 5 --out "$lab/freeze.json"
python3 -B tools/mag42/compare.py --frozen evidence/v42/mag-freeze.json --rounds 8 --out "$lab/app.json"
```
