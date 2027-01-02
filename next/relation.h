#ifndef GOODBOY_RELATION_H
#define GOODBOY_RELATION_H
#include "language.h"

typedef struct {
    int col, n, rows[MAX_ROWS];
} Conflict;

typedef struct {
    Program p;
    uint64_t allowed[MAX_CELLS];
    unsigned char decisions[MAX_CELLS];
    int legal_pairs;
} Model;

/* The answer indices in a row of the decision table start at zero.
 * Leave a conflict if there is no single answer for a class and context. */
int verify(Model *m, const Partition *plan, Conflict *why);
void explain_conflict(const Model *m, const Conflict *why);
void partition(const int64_t *values, int rows, Partition *plan);
void generate(const Model *m, const Partition *plan, int side);
int derive(Model *m, const Partition *plan, int explain, int terms, int feedback);
#endif
