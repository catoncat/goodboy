# Ablating action count

Use the original 553 lessons, source boundaries, card and compiler. Train `remember.boy` with all features or set feature two to 1 during training, leaving all 25 costs intact per row. Using 64 instead gave identical cards in all 14 fits. No node reads this feature after masking, so use ordinary inputs with `ap_choose`. Choosing a fixed method per training fold yielded method 15 in all 13 folds.

| Original course | Fixed | All features | Masked |
|---|---:|---:|---:|
| Training cost on all rows | 2,287,316 | 1,886,640 | 1,918,152 |
| Leave one source out, combined | 2,287,316 | 3,233,712 | 2,678,736 |
| Per-task minima in held sources, including ties | 123 | 96 | 96 |

Masking reduced costs on 46 rows, tied 431 and raised 76. Source totals split 1/7/5. The 1,026,498 saved on confirm3 outweighed an extra 471,522 elsewhere. Combined cost fell 17.16% yet remained 17.11% above fixed. No stored cost hit the limit. These records cannot predict timing or new-task success.

Substitute each of the other 63 legal counts per held-source row. All features switched choice on 5,639 of 34,839 pairs, masked on zero. Increases alone yielded 4,838 of 30,715 switches. These are sensitivity checks without assigning hypothetical costs to modified problems.

## Two confounders

- Twelve of 13 sources use constant action counts. Count alone identifies the source on 513 of 553 rows. Grouping by the other four features yields 15 mixed-count cells, seven of which save cost with count-specific choices. Even with hindsight, masking raises in-sample cost by 9,070. Also fix source and no mixed cells remain. The course cannot separate count from source.
- Appending permanently disabled actions preserves existing IDs and optimal answers. Yet a full cold `ap_graph` expansion of F states checks and calls `step` F more times per extra action, adding 2F in cost without an edge. Sequential search may stop after a silent solution without checking the tail. A budget overrun can yield unknown. Equal answers allow different work and optimal methods.

## Reproduce

From a built repository root run the following. Omit `--save` for stdout only. The card needs a new path.

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  nice -n 16 python3 -B tests/refine43/noaction.py --save "$d/rebuilt.mem"
  cmp evidence/refine43/study/noaction.mem "$d/rebuilt.mem"
)
```

In the [record](../../evidence/refine43/study/report.txt), `best_*` counts minimum-cost hits, `less same more` compares masked with full, `affected_*` counts tasks changing at least once and `*_pairs` counts changed pairs. The full-course masked card is `noaction.mem`.
