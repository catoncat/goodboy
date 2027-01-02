/* Research build only. Substitute for runtime/order.c, not alongside it. */
#include "order.h"

#include <stdio.h>
#include <stdlib.h>

static uint32_t *table(uint32_t n) {
    uint32_t *data = calloc(n, sizeof *data);
    if (!data) {
        fputs("rc_order: out of memory\n", stderr);
        exit(EXIT_FAILURE);
    }
    return data;
}

/* Counts become exclusive offsets. The final sum is n and fits in u32. */
static void offsets(uint32_t *count, uint32_t width) {
    uint32_t sum = 0;
    for (uint32_t i = 0; i < width; ++i) {
        uint32_t previous = count[i];
        count[i] = sum;
        sum += previous;
    }
}

static void counting(const uint32_t *keys, uint32_t n, uint32_t *ids,
                     uint32_t reverse, uint32_t low, uint32_t width) {
    uint32_t *count = table(width);
    for (uint32_t i = 0; i < n; ++i) ++count[keys[i] - low];
    offsets(count, width);
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t id = reverse ? n - 1 - i : i;
        ids[count[keys[id] - low]++] = id;
    }
    free(count);
}

static void radix(const uint32_t *keys, uint32_t n, uint32_t *ids,
                  uint32_t reverse, uint32_t varied, unsigned bits) {
    uint32_t mask = (1u << bits) - 1;
    unsigned shifts[4], passes = 0;
    for (unsigned shift = 0; shift < 32; shift += bits) {
        if ((varied >> shift) & mask) shifts[passes++] = shift;
    }
    /* Choose the first destination so the last pass always lands in ids.
     * A permutation changes the scatter order but never the histogram. */
    uint32_t *scratch = passes > 1 ? table(n) : NULL;
    uint32_t *out = (passes & 1) ? ids : scratch;
    const uint32_t *in = NULL;
    for (unsigned pass = 0; pass < passes; ++pass) {
        unsigned shift = shifts[pass];
        uint32_t count[2048];
        for (uint32_t i = 0; i <= mask; ++i) count[i] = 0;
        for (uint32_t i = 0; i < n; ++i) ++count[(keys[i] >> shift) & mask];
        offsets(count, mask + 1);
        for (uint32_t i = 0; i < n; ++i) {
            uint32_t id = in ? in[i] : (reverse ? n - 1 - i : i);
            out[count[(keys[id] >> shift) & mask]++] = id;
        }
        in = out;
        out = out == ids ? scratch : ids;
    }
    free(scratch);
}

static void in_order(const uint32_t *keys, uint32_t n, uint32_t *ids, uint32_t reverse) {
    if (!reverse) {
        for (uint32_t i = 0; i < n; ++i) ids[i] = i;
        return;
    }
    // Ordering by descending index changes only runs of equal keys.
    for (uint32_t begin = 0; begin < n;) {
        uint32_t end = begin + 1;
        while (end < n && keys[end] == keys[begin]) ++end;
        for (uint32_t i = begin; i < end; ++i) ids[i] = begin + (end - 1 - i);
        begin = end;
    }
}

static void insertion(const uint32_t *keys, uint32_t n, uint32_t *ids, uint32_t reverse) {
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t id = reverse ? n - 1 - i : i, j = i;
        while (j && keys[ids[j - 1]] > keys[id]) {
            ids[j] = ids[j - 1];
            --j;
        }
        ids[j] = id;
    }
}

static void descending_runs(const uint32_t *keys, uint32_t n, uint32_t *ids, uint32_t reverse) {
    if (reverse) {
        for (uint32_t i = 0; i < n; ++i) ids[i] = n - 1 - i;
        return;
    }
    for (uint32_t end = n, out = 0; end;) {
        uint32_t begin = end - 1;
        while (begin && keys[begin - 1] == keys[end - 1]) --begin;
        for (uint32_t i = begin; i < end; ++i) ids[out++] = i;
        end = begin;
    }
}

/* Four 64-key windows. A page here means 1024 contiguous histogram
 * counters, indexed relative to the actual low key, not virtual memory.
 * Called only for spans <= 262144, so a 256-bit set covers every page. */
static int scattered(const uint32_t *keys, uint32_t n, uint32_t low) {
    unsigned pages = 0;
    for (unsigned w = 0; w < 4; ++w) {
        const uint32_t *window = keys + (uint64_t)(n - 64) * (2*w + 1) / 8;
        uint64_t seen[4] = {0};
        for (unsigned i = 0; i < 64; ++i) {
            unsigned page = (window[i] - low) >> 10;
            seen[page >> 6] |= (uint64_t)1 << (page & 63);
        }
        for (unsigned i = 0; i < 4; ++i)
            for (uint64_t bits = seen[i]; bits; bits &= bits - 1) ++pages;
    }
    if (pages <= 106) return 0;  // frozen in evidence/locality-order.md

    /* A small vocabulary scattered across far-apart pages still fits in
     * cache. Confirm diversity at a finer scale, in different windows. */
    uint64_t lines[256] = {0};
    for (unsigned w = 0; w < 8; ++w) {
        const uint32_t *window = keys + (uint64_t)(n - 64) * (2*w + 1) / 16;
        for (unsigned i = 0; i < 64; ++i) {
            unsigned line = (window[i] - low) >> 4;
            lines[line >> 6] |= (uint64_t)1 << (line & 63);
        }
    }
    unsigned distinct = 0;
    for (unsigned i = 0; i < 256; ++i)
        for (uint64_t bits = lines[i]; bits; bits &= bits - 1) ++distinct;
    return distinct > 480;  // at most 31 repeats among 512 sampled groups
}

/* Learned by tools/learn_order.py. All decisions use the observed keys. */
#ifndef RC_ORDER_RULE
#define RC_ORDER_RULE ((sorted || descending) ? RC_ORDER_RUNS : (width <= (uint64_t)n * 8 ? RC_ORDER_COUNT : (n <= 1536u ? RC_ORDER_INSERT : RC_ORDER_WIDE)))
#endif

void rc_order(const uint32_t *keys, uint32_t n, uint32_t *ids,
              uint32_t descending_ties, uint32_t policy) {
    if (!n) return;
    int sorted = 1, descending = 1;
    uint32_t low = keys[0], high = low, varied = 0;
    for (uint32_t i = 1; i < n; ++i) {
        uint32_t k = keys[i];
        sorted &= k >= keys[i - 1];
        descending &= k <= keys[i - 1];
        if (k < low) low = k;
        if (k > high) high = k;
        varied |= k ^ keys[0];
    }
    if (!varied) {
        for (uint32_t i = 0; i < n; ++i)
            ids[i] = descending_ties ? n - 1 - i : i;
        return;
    }

    uint64_t width = (uint64_t)high - low + 1;
    if (policy == RC_ORDER_AUTO) {
        policy = RC_ORDER_RULE;
        /* Restrict the extra observation to the studied crossover range.
         * A shifted span crossing a 22-bit boundary needs a third radix
         * pass, outside the two-pass comparison that trained the rule. */
        if (policy == RC_ORDER_COUNT && n >= 24u * 1024 && n <= 80u * 1024 &&
            width >= 131072 && width <= 262144 && width >= 2u * n &&
            !(varied >> 22) && scattered(keys, n, low))
            policy = RC_ORDER_WIDE;
    }
    if ((policy == RC_ORDER_LEGACY || policy == RC_ORDER_RUNS) && sorted) {
        in_order(keys, n, ids, descending_ties);
    } else if (policy == RC_ORDER_RUNS && descending) {
        descending_runs(keys, n, ids, descending_ties);
    } else if (policy == RC_ORDER_INSERT && n <= 128) {
        insertion(keys, n, ids, descending_ties);
    } else if (policy == RC_ORDER_COUNT && width <= 262144 &&
               (width <= 256 || width <= (uint64_t)n * 8)) {
        counting(keys, n, ids, descending_ties, low, (uint32_t)width);
    } else if ((policy == RC_ORDER_RANGE || policy == RC_ORDER_LEGACY) &&
               width <= 65536 && (width <= 256 || width <= n)) {
        counting(keys, n, ids, descending_ties, low, (uint32_t)width);
    } else if (policy == RC_ORDER_WIDE) {
        radix(keys, n, ids, descending_ties, varied, 11);
    } else {
        radix(keys, n, ids, descending_ties, varied, 8);
    }
}
