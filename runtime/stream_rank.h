#ifndef GOODBOY_STREAM_RANK_H
#define GOODBOY_STREAM_RANK_H

#include "order.h"
#include <stdint.h>
#include <stdlib.h>

/* Runtime support for a stream of keys followed by stable ordering.
 * Caller supplies disjoint arrays keys[n], ids[n]. Use exactly n puts in
 * original order, then finish once. The handle owns its histogram. Do not
 * copy an active handle or mutate keys before finishing. A width is a hint
 * about [0,width), never a promise used for unchecked array indexing. */
typedef struct {
    uint32_t *keys, *bins;
    uint32_t n, used, width;
} RcRank;

enum { RC_RANK_SAMPLE = 32, RC_RANK_MIN = 256, RC_RANK_MAX_BINS = 65536 };

static inline RcRank rc_rank_begin(uint32_t *keys, uint32_t n, uint64_t width) {
    if (n && !keys) abort();
    // Avoid clearing more counters than records and cap scratch at 256 KiB.
    if (n < RC_RANK_MIN || width < 2 || width > n || width > RC_RANK_MAX_BINS)
        width = 0;
    RcRank r = {keys, NULL, n, 0, (uint32_t)width};
    return r;
}

static inline void rc_rank_probe(RcRank *r) {
    const uint32_t *a = r->keys;
    unsigned up = 0, down = 0;
    uint32_t largest = a[0];
    for (uint32_t i = 1; i < RC_RANK_SAMPLE; ++i) {
        up |= a[i] > a[i - 1];
        down |= a[i] < a[i - 1];
        if (a[i] > largest) largest = a[i];
    }
    // Let the full sorter handle monotone prefixes (including constants).
    if (!up || !down || largest >= r->width) return;
    r->bins = calloc(r->width, sizeof *r->bins);
    if (r->bins)
        for (uint32_t i = 0; i < RC_RANK_SAMPLE; ++i) ++r->bins[a[i]];
}

static inline void rc_rank_put(RcRank *r, uint32_t key) {
    uint32_t i = r->used;
    if (i >= r->n) abort();
    r->keys[i] = key;
    r->used = i + 1;
    if (r->bins) {
        if (key < r->width) {
            ++r->bins[key];
        } else {
            // All keys are still materialized. Never reactivate after a miss.
            free(r->bins);
            r->bins = NULL;
        }
    } else if (i == RC_RANK_SAMPLE - 1 && r->width) {
        rc_rank_probe(r);
    }
}

// Return 1 if the histogram was used, 0 if ordinary ordering took over.
static inline int rc_rank_finish(RcRank *r, uint32_t *ids, uint32_t descending_ties) {
    if (r->used != r->n || (r->n && (!ids || ids == r->keys))) abort();
    uint32_t *bins = r->bins;
    if (!bins) {
        rc_order(r->keys, r->n, ids, descending_ties, RC_ORDER_AUTO);
        return 0;
    }
    uint32_t total = 0;
    for (uint32_t k = 0; k < r->width; ++k) {
        uint32_t count = bins[k];
        bins[k] = total;
        total += count;
    }
    for (uint32_t i = 0; i < r->n; ++i) {
        uint32_t id = descending_ties ? r->n - 1 - i : i;
        ids[bins[r->keys[id]]++] = id;
    }
    free(bins);
    r->bins = NULL;
    return 1;
}
#endif
