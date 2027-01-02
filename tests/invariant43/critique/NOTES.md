# One vacuous start can change the selected policy

Run `python3 -B review.py ROOT MODEL` to reproduce the [per-case record](review.txt) on 100 old exercises. This is a post-hoc stress test. Work counts transition reads.

## Same accepted words, different search costs

An unchanged action language need not preserve the best search method. Even a fixed algorithm can change cost with representation size and verification order. Compare both branches on the same rewritten input.

Add an unreachable state fixed by every button and require it to end at itself. This holds for every word, including the empty word. The independent checker proved all 100 pairs equivalent.

Gate 4 had no branch changes on native rewrites but switched on 21 of these cases. Ten improved and eleven regressed. Fixing the original policy cost 285,163 reads across all rewritten inputs. Reselection cost 318,729, an extra 33,566. Forcing invariance everywhere would also forfeit ten real gains.

On exercise 31, the minimum allowance of 16,384 yielded `acdead` before adding the condition and unknown afterward. Originally 24 constrained starts targeted two states, one required 16 times. The rewrite has 25 starts, three targets and the same largest frequency. The gate quantity moves from 2 × 16 − 24 = 8 to 3 × 16 − 25 = 23 across threshold 12.

| Input | Branch | Reads at 50,000 | Answer at 16,384 |
|---|---:|---:|---|
| Original | 449 | 12,968 | acdead |
| Rewritten, fixed branch | 449 | 12,994 | acdead |
| Rewritten, selected branch | 411 | 42,923 | Unknown |

Representation alone added 26 reads. Switching added 29,929 more. Keeping the branch restores success on the same rewritten problem.

## Native rewrites

Let n be positions, m buttons, k constrained starts, q distinct targets and h the largest target frequency.

- Gate 0 compares m × k − n with 76. Gate 1 compares m × k − h with 84. Their original branches, words, counts and counterexample traces match. After native `edit 64` they diverged on eleven cases. Gate 1 saved reads on eight and lost on three, with totals 355,710 → 297,836. Gate 1 changed no branch relative to its own original choices but changed counterexample order on 70 cases.
- `write_variant` keeps every constraint and adds only unconstrained starts. Thus m, k, q and h remain constant. Every gate using only those quantities is stable by construction.

## Scope of discovery

- `edit.boy` computes indistinguishable positions and allowed successor substitutions. Its target coloring, refinement, copying only non-target rows and synchronized edits are supplied rules. At convergence colors are preserved under every successor, so induction preserves all words. Early stopping lacks that guarantee.
- `wire.boy` found the unique nonidentity two-state law among 14⁶ position-wise wirings. Generalization assumes a period-two bijection and synchronously renames positions and targets. There is only one nonidentity bijection of two points. The extension and certificate were supplied.
- `order.boy` observations, `learn.boy` selection costs and `gate.boy` grammar and minimum group size were fixed. The program learned an expression, threshold and two branch orders. Gate 4's expression 134 equals manual baseline 221, q × h − k. This provides no evidence of a new statistic.
