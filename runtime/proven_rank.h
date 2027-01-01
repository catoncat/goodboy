#ifndef GOODBOY_PROVEN_RANK_H
#define GOODBOY_PROVEN_RANK_H
#include "stream_rank.h"

/*
 * Only for a compiler-proven uint32_t key in [0, width). A width of zero
 * means no proof. For a speculative bound use RcRank instead.
 * Arrays are disjoint, private to the statement and have n elements each.
 * The producer runs once per index in increasing order. It assigns result
 * and cannot transfer control outside its block, mutate the index, or
 * access the output arrays. __ra_pr_ names are reserved by the compiler.
 */

/* Read at most one eighth of the keys, capped at 1 KiB. A constant
 * initial run no longer forces a full scan on short blocked streams. */
static inline uint32_t rc_proven_prefix(uint32_t n, uint64_t width) {
    if (n < RC_RANK_MIN || width < 2 || width > n || width > RC_RANK_MAX_BINS)
        return 0;
    return n / 8 < 256 ? n / 8 : 256;
}

static inline uint32_t *rc_proven_histogram(const uint32_t *keys, uint32_t width,
                                            uint32_t head, unsigned *inward) {
    unsigned up = 0, down = 0, repeated = 0;
    for (unsigned i = 1; i < head; ++i) {
        up |= keys[i] > keys[i - 1];
        down |= keys[i] < keys[i - 1];
        repeated += keys[i] == keys[i - 1];
    }
    if (!up || !down) return NULL;
    /* Adjacent repeats predict dependency chains on a single cursor.
     * Only pay for a second cursor per bin on repetitive inputs. */
    *inward = repeated * 2 >= head;
    uint32_t *bins = calloc(width * (1 + *inward), sizeof *bins);
    if (bins)
        for (unsigned i = 0; i < head; ++i) ++bins[keys[i]];
    return bins;
}

static inline void rc_proven_scatter(const uint32_t *keys, uint32_t *ids,
                                     uint32_t n, uint32_t *bins, uint32_t width,
                                     uint32_t reverse) {
    uint32_t offset = 0;
    for (uint32_t i = 0; i < width; ++i) {
        uint32_t count = bins[i];
        bins[i] = offset;
        offset += count;
    }
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t id = reverse ? n - i - 1 : i;
        ids[bins[keys[id]]++] = id;
    }
    free(bins);
}

/* The earliest unplaced id takes the leftmost available slot and
 * the latest takes the rightmost. Independent cursors preserve the
 * exact stable order even when both keys address the same bin. */
static inline void rc_proven_inward(const uint32_t *keys, uint32_t *ids,
                                    uint32_t n, uint32_t *lo, uint32_t width,
                                    uint32_t reverse) {
    uint32_t *hi = lo + width, total = 0;
    for (uint32_t k = 0; k < width; ++k) {
        uint32_t count = lo[k];
        lo[k] = total;
        total += count;
        hi[k] = total;
    }
    for (uint32_t i = 0; i < n / 2; ++i) {
        uint32_t left = reverse ? n - i - 1 : i;
        uint32_t right = reverse ? i : n - i - 1;
        ids[lo[keys[left]]++] = left;
        ids[--hi[keys[right]]] = right;
    }
    if (n & 1) ids[lo[keys[n / 2]]] = n / 2;
    free(lo);
}

#ifdef GOODBOY_VERIFY_PROVEN_RANK
#define RC_PROVEN_VERIFY(x, width) do { if ((width) && (x) >= (width)) abort(); } while (0)
#else
#define RC_PROVEN_VERIFY(x, width) ((void)0)
#endif

#define RC_PROVEN_PRODUCE(index, result, ...) \
    uint32_t result; \
    { __VA_ARGS__ } \
    RC_PROVEN_VERIFY(result, __ra_pr_width); \
    __ra_pr_keys[index] = (result)

#ifdef GOODBOY_DISABLE_PROVEN_RANK
#define RC_PROVEN_BODY(index, result, ...) \
    RcRank __ra_pr_state = rc_rank_begin(__ra_pr_keys, __ra_pr_n, __ra_pr_width); \
    for (uint32_t index = 0; index < __ra_pr_n; ++index) { \
        uint32_t result; \
        { __VA_ARGS__ } \
        RC_PROVEN_VERIFY(result, __ra_pr_width); \
        rc_rank_put(&__ra_pr_state, result); \
    } \
    rc_rank_finish(&__ra_pr_state, __ra_pr_ids, __ra_pr_reverse)
#else
/* Decide once after the prefix. The fused loop needs neither a range
 * test nor a check for a change of plan on every key. */
#define RC_PROVEN_BODY(index, result, ...) \
    uint32_t __ra_pr_head = rc_proven_prefix(__ra_pr_n, __ra_pr_width); \
    unsigned __ra_pr_inward = 0; \
    for (uint32_t index = 0; index < __ra_pr_head; ++index) { \
        RC_PROVEN_PRODUCE(index, result, __VA_ARGS__); \
    } \
    uint32_t *__ra_pr_bins = __ra_pr_head ? \
        rc_proven_histogram(__ra_pr_keys, (uint32_t)__ra_pr_width, \
                            __ra_pr_head, &__ra_pr_inward) : NULL; \
    if (__ra_pr_bins) { \
        for (uint32_t index = __ra_pr_head; index < __ra_pr_n; ++index) { \
            RC_PROVEN_PRODUCE(index, result, __VA_ARGS__); \
            ++__ra_pr_bins[result]; \
        } \
        if (__ra_pr_inward) \
            rc_proven_inward(__ra_pr_keys, __ra_pr_ids, __ra_pr_n, __ra_pr_bins, \
                             (uint32_t)__ra_pr_width, __ra_pr_reverse); \
        else \
            rc_proven_scatter(__ra_pr_keys, __ra_pr_ids, __ra_pr_n, __ra_pr_bins, \
                              (uint32_t)__ra_pr_width, __ra_pr_reverse); \
    } else { \
        for (uint32_t index = __ra_pr_head; index < __ra_pr_n; ++index) { \
            RC_PROVEN_PRODUCE(index, result, __VA_ARGS__); \
        } \
        rc_order(__ra_pr_keys, __ra_pr_n, __ra_pr_ids, __ra_pr_reverse, RC_ORDER_AUTO); \
    }
#endif

#define RC_PROVEN_RANK_WITH(keys, ids, n, width, reverse, index, result, ...) do { \
    uint32_t *__ra_pr_keys = (keys); \
    uint32_t *__ra_pr_ids = (ids); \
    const uint32_t __ra_pr_n = (n); \
    const uint64_t __ra_pr_width = (width); \
    const uint32_t __ra_pr_reverse = (reverse); \
    RC_PROVEN_BODY(index, result, __VA_ARGS__); \
} while (0)

#define RC_PROVEN_RANK(keys, ids, n, width, reverse, index, expr) \
    RC_PROVEN_RANK_WITH(keys, ids, n, width, reverse, index, __ra_pr_value, \
                        __ra_pr_value = (expr);)

/* For the exact producer x = a*x + b; yield x >> shift, in u32.
 * The fourth iterate is f^4(x) = a^4*x + b*(1+a)*(1+a^2) mod 2^32.
 * Advance four independent states together, starting with the state just
 * before this group. Explicit groups keep both stores and histogram updates
 * together on GCC, which can otherwise distribute the loop and compute
 * the same recurrence twice. The short prefix and tail use scalar steps.
 */
static inline uint32_t rc_proven_affine(uint32_t *keys, uint32_t *ids, uint32_t n,
                                       uint64_t width, uint32_t reverse, uint32_t x,
                                       uint32_t a, uint32_t b, uint32_t shift) {
    if (shift >= 32) abort();
#if defined(GOODBOY_DISABLE_AFFINE) || defined(GOODBOY_DISABLE_PROVEN_RANK)
    RC_PROVEN_RANK_WITH(keys, ids, n, width, reverse, i, result,
        x = x * a + b;
        result = x >> shift;
    );
#else
    /* The shift proves this bound even if a narrower hint was supplied. */
    uint64_t domain = UINT64_C(1) << (32 - shift);
    if (width && width < domain) width = domain;
    uint32_t head = rc_proven_prefix(n, width), i = 0;
    unsigned inward = 0;
    for (; i < head; ++i) {
        x = x * a + b;
        keys[i] = x >> shift;
    }
    uint32_t *bins = head ? rc_proven_histogram(keys, (uint32_t)width, head, &inward) : NULL;
    const uint32_t a2 = a * a, a4 = a2 * a2, b4 = b * (1u + a) * (1u + a2);
    uint32_t y = x * a + b, z = y * a + b, w = z * a + b;
    for (; n - i >= 4; i += 4) {
        x = x * a4 + b4;
        uint32_t k0 = y >> shift, k1 = z >> shift, k2 = w >> shift, k3 = x >> shift;
        y = y * a4 + b4;
        z = z * a4 + b4;
        w = w * a4 + b4;
        keys[i] = k0;
        keys[i + 1] = k1;
        keys[i + 2] = k2;
        keys[i + 3] = k3;
        if (bins) {
            ++bins[k0]; ++bins[k1]; ++bins[k2]; ++bins[k3];
        }
    }
    for (; i < n; ++i) {
        x = x * a + b;
        keys[i] = x >> shift;
        if (bins) ++bins[keys[i]];
    }
    if (!bins) rc_order(keys, n, ids, reverse, RC_ORDER_AUTO);
    else if (inward) rc_proven_inward(keys, ids, n, bins, (uint32_t)width, reverse);
    else rc_proven_scatter(keys, ids, n, bins, (uint32_t)width, reverse);
#endif
    return x;
}

#define RC_PROVEN_AFFINE(keys, ids, n, width, reverse, index, state, mul, add, shift) do { \
    uint32_t *const __ra_pr_state_ptr = &(state); \
    *__ra_pr_state_ptr = rc_proven_affine(keys, ids, n, width, reverse, \
                                          *__ra_pr_state_ptr, mul, add, shift); \
} while (0)
#endif
