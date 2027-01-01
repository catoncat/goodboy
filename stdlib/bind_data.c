#include "checked_runtime.h"

GbShortCounts gb_short_counts(U reserve) {
    GbShortCounts t = alloc(sizeof *t);
    *t = rc_counter(reserve);
    return t;
}

// The compact map's keys have at most seven nonzero bytes and are copied.
// A GbStr may be a view into a larger string, with no terminator at len.
void gb_count_add(GbShortCounts t, GbStr key) {
    if (!t) fail("uninitialized ShortCounts");
    if (key.len > 7) fail("counter key too long");
    char text[8];
    if (key.len) {
        if (memchr(key.data, 0, key.len)) fail("zero byte in counter key");
        memcpy(text, key.data, key.len);
    }
    text[key.len] = 0;
    rc_increment(t, text);
}

static int by_key(const void *a, const void *b) {
    const RcFrequency *const *left = a, *const *right = b;
    return strcmp((*left)->key, (*right)->key);
}

// Sort a view. Reordering the actual entries would invalidate hash buckets
// and any previously returned indices.
GbArray gb_count_lexical(GbShortCounts t) {
    U n = gb_count_size(t);
    U *order = rc_vector(n, sizeof *order);
    if (n) {
        const RcFrequency **p = rc_vector(n, sizeof *p);
        for (U i=0; i<n; ++i) p[i] = &t->entries[i];
        qsort(p, n, sizeof *p, by_key);
        for (U i=0; i<n; ++i) order[i] = (U)(p[i] - t->entries);
    }
    return (GbArray){order, n};
}

GbWindowQueue gb_window_queue(U window, U reserve) {
    GbWindowQueue q = alloc(sizeof *q);
    *q = rc_queue(window, reserve);
    return q;
}

GbLru gb_lru(U capacity, U keys, U ttl) {
    GbLru cache = alloc(sizeof *cache);
    *cache = lru_new(capacity, keys, ttl);
    return cache;
}
