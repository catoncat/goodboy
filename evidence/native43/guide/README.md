# A 214-byte ranking function

The controlled experiment varies only candidate ordering in one integer search engine. Every method gets 24 operations learned from 100 practice tasks, 12 observations, the same judge and a budget of 16,000 attempts. After searching simple expressions, the engine ranks candidates once, at the start of the outer iteration following attempt 4,200. Tasks solved earlier skip ranking. Each root operator gets the first 14 operands in ranked order and the same pairing schedule. Ordinary search continues until success or exhaustion. The baseline skips ranking altogether. The [protocol](../growth-plan.md) predates evaluation.

## Necessary conditions

The [complete function](../../../compiler/guide.h) occupies 214 UTF-8 bytes including types, whitespace, newlines and constants. Let a be a candidate output and b the target. For a maximum, any row where a exceeds b rules the operand out. The inequality reverses for a minimum. For multiplication a must divide b, and zero requires a zero target. Accepting −1 directly avoids signed remainder overflow on the smallest integer. Remaining candidates score one point per direct match. A score of −1 moves a candidate to the end. Even the highest score may have no compatible partner.

```c
static double guide(char o,const int64_t*x,const int64_t*y){
 int s=0;
 for(int i=0;i<12;i++){
  int64_t a=x[i],b=y[i];
  if(o=='m'?a>b:o=='n'?a<b:o=='*'?(a?a!=-1&&b%a:b!=0):0)return -1;
  s+=a==b;
 }
 return s;
}
```

The shared [search engine](../../../compiler/concept_search.h) occupies 6,259 bytes and the [queue and adapters](../../../compiler/concept_queue.h) 2,772. Including all concept headers brings the total to 24,183 bytes for scoring, storage, induction, generation, synthetic practice and experimental switches. The run also requires the [2,276-byte library](../growth/memory/100/grow.db), toolchain and system runtime. Timing and candidate count are common parameters tuned during development.

## Development and ablation

In a [pilot](../../../tests/native43/pilot.sh), the solver expressed `x²−y` as `(x²+x)−(y+x)`. Trying short combinations before reverse lookup eliminated the cancelling terms. Compare the [original](early.boy) and [revised](revised.boy) programs. On 64 generated development tasks, [unguided search passed 55](ablation.csv). Original order, direct matches and squared cosine each passed 54. These tasks were used for tuning.

| Score | Immediately after simple combinations | Delayed |
| --- | ---: | ---: |
| [First](first.h), one-sided bounds and cosine | [54](first.csv) | [58](late-first.csv) |
| [Second](later.h), divisibility, bounds and extra weights | [53](early-later.csv) | [59](later.csv) |
| [Extra weights removed](trim.h) | Untested | [59](trim.csv) |

Rejecting impossible factors unlocked task 29, `y * max(−x²,y)`. Early ranking picked branches for tasks 9 and 13 that happened to fit the 12 samples. Delaying ranking gave short expressions and ordinary search more time. Delayed original order and cosine each passed 55. Direct matches passed 57.

## Frozen results

The [92 cases](race.csv) comprise 28 tasks in two independently authored groups and 64 generated with new seeds and a different learned library using the development generator. The latter provide weaker evidence of transfer. After observing 12 points, each solver returned one expression. An independent C judge checked all 128 points. Every successful program also ran against all outputs, reusing builds for identical source across 86 distinct programs.

| Ranking | Recombined /16 | Other /12 | Same generator /64 | Passed | Wrong | Unsolved | Attempts | Search CPU ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| None | 11 | 2 | 41 | 54 | 9 | 29 | 744817 | 123.69 |
| First 14 in order | 9 | 2 | 33 | 44 | 7 | 41 | 878353 | 97.22 |
| Direct matches | 13 | 2 | 40 | 55 | 7 | 30 | 800695 | 98.37 |
| Squared cosine | 10 | 2 | 37 | 49 | 8 | 35 | 846126 | 96.00 |
| Recognition, log probability sum | 9 | 2 | 34 | 45 | 7 | 40 | 869920 | 101.78 |
| Recognition, mean per symbol | 9 | 2 | 33 | 44 | 7 | 41 | 878347 | 101.30 |
| **214 bytes** | **14** | **2** | **45** | **61** | **7** | **24** | **737149** | **89.22** |

A later audit identified task 105 as a duplicate of training task 68. Every method solved it. Excluding it leaves 60/91 for the compact scorer, 53/91 for the baseline and 44/91 for the stronger network adapter. Equivalent formulas may still occur under the shared generator. The other-domain group showed no gain. These results establish neither significance nor a general advantage.

The [reference recognizer](https://github.com/ellisk42/ec/blob/cb0e63f5c33cd2de360b791038b0f5272750270e/dreamcoder/recognition.py) used [independent training](../reference/train.log) on 1,024 synthetic programs with 3,072 updates, 16,113 parameters and a 69,417-byte file. Symbol order is `*+-mnaxy01`. The adapters sum or average log probabilities over prefix expansions. The network predicts grammar probabilities. Goodboy also uses intermediate values obtained during search. Both receive the same inputs. The experiment excludes DreamCoder's enumerator, contextual grammar and full library learning cycle. Distribution, model size, adapter and budget affect the gap. See [integration and retraining](../../../tests/native43/reference/README.md).

Search CPU includes library loading, proposal and code generation. Total wall time across separate CLI processes including startup ranged from 0.91 to 1.19 seconds per method. The compact scorer took 0.914 s and the two network adapters 0.913 and 0.927 s, plus a shared [inference pass](neural.log) of about 92 ms and cold loading of about 1.26 s. Compilation and independent verification are separate. Lookup, generation and scoring each count once despite different costs. Median attempts on successful tasks were 3,861 for the compact scorer, 2,959 unguided and 2,356 for whole-expression probability, each over different solved sets. These single timings are sensitive to shared load.

## Replay

Run from the research archive root. The first experiment runs offline. The second reuses [recorded log probabilities](prior.txt). To recompute them, replace the score option with `--network /path/to/venv/bin/python`.

```sh
make -s kit
D=$(mktemp -d)
nice -n 15 sh tests/native43/replay_guide.sh "$D/dev"
nice -n 15 python3 -B tests/native43/race.py "$D/race" --db evidence/native43/growth/memory/100/grow.db --scores evidence/native43/guide/prior.txt
cut -d, -f1-7,10- "$D/race/race.csv" > "$D/answers"
cut -d, -f1-7,10- evidence/native43/guide/race.csv | cmp - "$D/answers"
```
