#ifndef GOODBOY_CHECKED_RUNTIME_H
#define GOODBOY_CHECKED_RUNTIME_H
#include "plain.h"
typedef struct { void *data; U size; } GbArray;

static inline int64_t gb_idiv(int64_t a, int64_t b, bool rem) {
    if (!b) fail("division by zero");
    if (a == INT64_MIN && b == -1) return rem ? 0 : INT64_MIN;
    return rem ? a % b : a / b;
}
static inline U gb_udiv(U a, U b, bool rem) {
    if (!b) fail("division by zero");
    return rem ? a % b : a / b;
}
static inline U gb_shift(U n) {
    if (n >= 32) fail("shift count outside 0..31");
    return n;
}
#endif
