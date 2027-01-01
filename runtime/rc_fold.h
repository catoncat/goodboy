#ifndef GOODBOY_RC_FOLD_H
#define GOODBOY_RC_FOLD_H
#include <stdint.h>

/* h = h * factor + term(i), modulo 2^32. The producer cannot observe
 * intermediate h values. Each expansion has a private scope and executes
 * in index order. No producer may jump out or mutate the loop index. */
#define RC_FOLD_LANE(index, term, offset, accumulator, multiplier, ...) do { \
    const uint32_t index = __ra_fd_i + (offset); \
    (void)(index); \
    uint32_t term; \
    { __VA_ARGS__ } \
    (accumulator) = (accumulator) * (multiplier) + (term); \
} while (0)

#ifdef GOODBOY_DISABLE_FOLD
#define RC_FOLD_GROUPS(index, term, ...) ((void)0)
#else
/* The initial accumulator occupies the least-significant lane. After
 * each group, x*c^3 + y*c^2 + z*c + h equals the serial accumulator. */
#define RC_FOLD_GROUPS(index, term, ...) do { \
    const uint32_t __ra_fd_q = __ra_fd_c * __ra_fd_c * __ra_fd_c * __ra_fd_c; \
    uint32_t __ra_fd_x = 0, __ra_fd_y = 0, __ra_fd_z = 0; \
    for (; __ra_fd_n - __ra_fd_i >= 4; __ra_fd_i += 4) { \
        RC_FOLD_LANE(index, term, 0, __ra_fd_x, __ra_fd_q, __VA_ARGS__); \
        RC_FOLD_LANE(index, term, 1, __ra_fd_y, __ra_fd_q, __VA_ARGS__); \
        RC_FOLD_LANE(index, term, 2, __ra_fd_z, __ra_fd_q, __VA_ARGS__); \
        RC_FOLD_LANE(index, term, 3, __ra_fd_h, __ra_fd_q, __VA_ARGS__); \
    } \
    __ra_fd_h += ((__ra_fd_x * __ra_fd_c + __ra_fd_y) * __ra_fd_c + __ra_fd_z) * __ra_fd_c; \
} while (0)
#endif

#define RC_FOLD_WITH(dest, initial, n, factor, index, term, ...) do { \
    uint32_t __ra_fd_h = (initial); \
    const uint32_t __ra_fd_n = (n); \
    const uint32_t __ra_fd_c = (factor); \
    uint32_t __ra_fd_i = 0; \
    RC_FOLD_GROUPS(index, term, __VA_ARGS__); \
    for (; __ra_fd_i < __ra_fd_n; ++__ra_fd_i) { \
        RC_FOLD_LANE(index, term, 0, __ra_fd_h, __ra_fd_c, __VA_ARGS__); \
    } \
    (dest) = __ra_fd_h; \
} while (0)
#endif
