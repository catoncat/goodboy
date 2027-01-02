#ifndef GB_SYNTH_H
#define GB_SYNTH_H
#include <stdint.h>
#include <stddef.h>
/* allow[r*cols+c] is nonempty. An intersection must remain nonempty
 * for every column of each group. Find as few groups as possible.
 * Valid for 1..128 rows, 1..4096 columns, rows*cols<=65536, 1..64 outputs.
 * A work unit is one attempted assignment of a row to a group. */
typedef struct {
    int count;         /* feasible group count. IDs are dense, starting at 0 */
    int group[128];
    int proven;        /* 1 only if no smaller grouping exists */
    uint64_t work;     /* attempted assignments, including failed attempts */
} Partition;
/* Budget applies to improving a feasible plan. A singleton baseline is free.
 * Never go over budget. Return zero on success even if not proven optimal.
 * Negative for allocation/invalid input. Caller always revalidates. */
int synthesize(int rows, int cols, const uint64_t *allow, uint64_t budget, Partition *out);
#endif
