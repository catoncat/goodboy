# Cross-task learning study

## Search policies

A–F implement the same [search interface](../../tests/learn43/interface.md). Each implementation learns from 100 tasks. The independent evaluator then compares a trained instance to the same implementation with its experience cleared. Both receive the same search budget and observations on each new task. The primary measure is the number of correct programs. The evaluation also records incorrect answers, wasted attempts and resource consumption. The search programs run without network services or neural components.

On the first 120 selection tasks, the respective changes were −6, +1, 0, 0, +2 and −1 correct answers. The strongest empty library solved 92. All six methods reused intermediate expressions from successful solutions. The second round tested alternatives to this shared assumption, preserving the initial versions. Every method saw its own first-round failures, the 12 initial examples and 116 extra check points per task. The complete 3,249-point judgment and the final held-out tasks were separate from the examples supplied to the solver. The second development budget was about 50 CPU seconds, 160 MiB of memory and 40 MiB of disk per implementation.

## Independent task generators

The grammar uses terminals `x y 0 1`, unary absolute value `a` and binary `+ - * m n`, where `m` and `n` denote maximum and minimum. Prefix programs contain at most 75 characters with no spaces. All intermediate values must have magnitude below one billion on the integer square [−28,28]². The generators target three to nine operations, at least half with five to nine. Behavioral duplicates and degenerate functions can make the apparent program size misleading.

Each Python generator exports `problems(split, seed)`, returning ordered category and expression pairs for splits 1 and 2 and a nonnegative 32-bit seed. The first problem in each split is fixed in advance. The evaluator checks behavioral overlap with the course and between splits.

| Set | Design target per split |
| --- | --- |
| G | At least 30 hand-authored applications with different settings and formulas |
| H | 140 generated combinations with at least 120 distinct functions |
| I | 66 applications or mathematical problems, with at least 128 distinct behaviors over both splits |
| L | At least 70 tasks for the message transfer test |
| O | At least 70 tasks for the replication |

## Information transfer

J and K implement the [message interface](../../tests/learn43/CHANNEL.md). The reference is frozen F2 with its 100-task state. Controls use an empty message, random bits of the same length, shuffled bits and the unmodified baseline. The messages cannot contain held-out answers. The evaluation measures the programs the receiver can produce after the message is fixed.

For the direct-choice comparison, M and N each receive 32 anonymized pairs. Each pair has 12 rows containing `x`, `y`, a target and two candidate outputs. Left and right positions are randomized. M records one choice directly. N first writes a rule and then applies it. The receiver gets only 32 bits in order, with 0 for left and 1 for right. It cannot access the written rule. This tests transfer of observable decisions.
