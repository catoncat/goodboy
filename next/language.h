#ifndef GOODBOY_LANGUAGE_H
#define GOODBOY_LANGUAGE_H

#include <inttypes.h>
#include <stdint.h>
#include "synth.h"

enum { MAX_AXES = 24, MAX_NAMES = 256, MAX_NODES = 2048, MAX_RULES = 256,
       MAX_GUESSES = 24, MAX_ROWS = 128, MAX_COLS = 4096, MAX_CELLS = 65536,
       MAX_REFINES = 24, MAX_TRIES = 24, MAX_BINDERS = 8, NAME_SIZE = 48 };
enum { BEFORE = 1, AFTER = 2, RESULT = 4, PARAM = 8, CLASH = 16, CHOICE = 32 };
enum { NUMBER = 256, ID, AND, OR, EQ, NE, LE, GE, NEG, VAR, RANGE, CAN, ALL };

typedef struct {
    char name[NAME_SIZE];
    int lo, hi;
} Axis;

typedef struct {
    int op, left, right, deps, line;
    int64_t value;
} Expr;

typedef struct {
    char name[NAME_SIZE];
    int expr;
    Axis param;
    char source[4096];
} Guess;

typedef struct {
    char name[NAME_SIZE];
    int expr, nparams, domain[MAX_BINDERS];
} Refinement;

typedef struct {
    int count, rule[MAX_REFINES];
} Trial;

typedef struct {
    Axis axis[MAX_AXES];
    int early, late, rows, cols, answers;
    int given[MAX_RULES], accept[MAX_RULES], ngiven, naccept;
    Expr tree[MAX_NODES];
    int nodes;
    Guess guesses[MAX_GUESSES];
    int nguess, first_idea;
    Refinement refinements[MAX_REFINES];
    Trial tries[MAX_TRIES];
    int nrefines, ntries;
} Program;

typedef struct {
    int64_t vars[MAX_AXES + MAX_BINDERS], cache[MAX_NODES];
    unsigned stamp[MAX_NODES], epoch;
    int fault;
    /* Set only while evaluating a refinement question. */
    const uint64_t *allowed;
    const int *clash;
    int nclash, remaining;
} Eval;

void read_program(Program *p, const char *path, const char *ideas);
void unpack(const Program *p, int row, int col, Eval *e);
void reset_eval(Eval *e);
int64_t evaluate(const Program *p, Eval *e, int node);
int legal(const Program *p, Eval *e);
int accepts(const Program *p, Eval *e);

#endif
