#ifndef GOODBOY_LANGUAGE_H
#define GOODBOY_LANGUAGE_H

#include <inttypes.h>
#include <stdint.h>
#include "synth.h"

enum { MAX_AXES = 24, MAX_NAMES = 256, MAX_NODES = 2048, MAX_RULES = 256,
       MAX_GUESSES = 24, MAX_ROWS = 128, MAX_CELLS = 65536, NAME_SIZE = 48 };
enum { BEFORE = 1, AFTER = 2, RESULT = 4, PARAM = 8 };
enum { NUMBER = 256, ID, AND, OR, EQ, NE, LE, GE, NEG, VAR, RANGE };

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
    Axis axis[MAX_AXES];
    int early, late, rows, cols, answers;
    int given[MAX_RULES], accept[MAX_RULES], ngiven, naccept;
    Expr tree[MAX_NODES];
    int nodes;
    Guess guesses[MAX_GUESSES];
    int nguess, first_idea;
} Program;

typedef struct {
    int64_t vars[MAX_AXES + 1], cache[MAX_NODES];
    unsigned stamp[MAX_NODES], epoch;
    int fault;
} Eval;

void read_program(Program *p, const char *path, const char *ideas);
void unpack(const Program *p, int row, int col, Eval *e);
void reset_eval(Eval *e);
int64_t evaluate(const Program *p, Eval *e, int node);
int legal(const Program *p, Eval *e);
int accepts(const Program *p, Eval *e);

#endif
