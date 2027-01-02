#ifndef GOODBOY_MAG42_CYCLE_H
#define GOODBOY_MAG42_CYCLE_H

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

/* Experimental additive producer. As in rc_proven_affine, keys and ids
 * are disjoint arrays of n elements. A miss leaves both and end untouched. */
static inline int gb_cycle_rank(uint32_t *keys, uint32_t *ids, uint32_t n,
                                uint32_t reverse, uint32_t x, uint32_t a,
                                uint32_t b, uint32_t shift, uint32_t *end) {
    if (a != 1 || !shift || shift >= 32 || !b ||
        (b & ((UINT32_C(1) << shift) - 1))) return 0;

    /* Drop every invariant low bit. The remaining increment is odd,
     * so exactly one first-cycle index visits each slot in key order.
     * slot = (x >> shift) / lowbit(b >> shift), even for unaligned x. */
    unsigned low = (unsigned)__builtin_ctz(b);
    uint32_t period = UINT32_C(1) << (32 - low);
    if (period > n || period > 65536) return 0;
    uint16_t *first = malloc(period * sizeof *first);
    if (!first) return 0;
    for (uint32_t i = 0; i < period; ++i) {
        x += b;
        keys[i] = x >> shift;
        first[x >> low] = (uint16_t)i;
    }
    /* x has returned to its original value. Copy complete repetitions
     * in growing batches, shortening only the last copy. */
    for (uint32_t done = period; done < n;) {
        uint32_t take = n - done < done ? n - done : done;
        memcpy(keys + done, keys, take * sizeof *keys);
        done += take;
    }
    uint32_t cycles = n >> (32 - low), extra = n & (period - 1);
    uint32_t stride = reverse ? 0u - period : period;
    for (uint32_t slot = 0; slot < period; ++slot) {
        uint32_t id = first[slot], count = cycles + (id < extra);
        if (reverse) id += (count - 1) * period;
        do {
            *ids++ = id;
            id += stride;
        } while (--count);
    }
    free(first);
    *end = x + extra * b;
    return 1;
}

#endif
