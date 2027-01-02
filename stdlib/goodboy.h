#ifndef GOODBOY_H
#define GOODBOY_H
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <ctype.h>
#include <time.h>
#include <math.h>

typedef uint32_t U;
typedef int32_t I;
typedef uint64_t Z;
typedef double F;
typedef uint8_t B;
typedef struct { char *s; U n, cap; } Buf;

_Noreturn void fail(const char *msg);
void *alloc(size_t bytes);
void *rc_vector(size_t count, size_t width);
void rc_reset(void);
typedef struct { void *block; size_t used; void *cleanup; } RcMark;
void rc_on_release(void (*cleanup)(void *),void *value);
RcMark rc_mark(void);
void rc_rewind(RcMark mark);
typedef struct { void *pool, *current, *cleanup; } RcParent;
RcParent rc_enter_trial(void);
void *rc_leave_trial(RcParent parent);
void rc_free_trial(void *storage);
U fnv(const void *data, size_t n);
void append(Buf *b, const void *data, U n);
void add(Buf *b, const char *text);
void number(Buf *b, U value);
void put(Buf *b, char c);

static inline size_t rc_index(size_t i, size_t n) {
    if (i >= n) fail("index out of bounds");
    return i;
}
typedef struct {
    const char *name;
    U arity;
    U (*function)(U, U, U);
} RcEntry;
extern const RcEntry rc_entries[];
int rc_run_jobs(int argc, char **argv);
#include "order.h"
#include "api.h"
#endif
