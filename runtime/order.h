#ifndef GOODBOY_ORDER_H
#define GOODBOY_ORDER_H

#include <stdint.h>

enum { RC_ORDER_AUTO = 0, RC_ORDER_RADIX = 1, RC_ORDER_COUNT = 2, RC_ORDER_RANGE = 3,
       RC_ORDER_LEGACY = 4, RC_ORDER_INSERT = 5, RC_ORDER_WIDE = 6, RC_ORDER_RUNS = 7 };

/* Write the indices into ids in ascending unsigned key order. Equal keys
 * keep input order, or reverse input order when descending_ties is set.
 * keys and ids are disjoint arrays of n elements. Both may be null for n=0.
 * AUTO applies an offline-trained policy. LEGACY is the previous hand-written
 * dispatch. RANGE uses only length and span. COUNT, INSERT and RUNS fall
 * back to byte radix outside their valid budgets or layouts. WIDE uses
 * 11-bit digits. Allocation failure terminates the process. */
void rc_order(const uint32_t *keys, uint32_t n, uint32_t *ids,
              uint32_t descending_ties, uint32_t policy);

#endif
